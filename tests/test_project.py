"""Regression checks for leakage, held-out results and the Streamlit entry point."""
import json
import unittest

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix
from streamlit.testing.v1 import AppTest

from telco.schema import ADDONS, DATA, FEATURES, MODEL, RESULTS, ROOT, clean_features
from telco.train import split_ids


class ProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pd.read_csv(DATA)
        cls.model = joblib.load(MODEL)
        cls.metrics = json.loads((RESULTS / "metrics.json").read_text(encoding="utf-8"))

    def test_customer_split_and_training_only_scaler(self):
        parts = split_ids(self.data)
        all_ids = [self.data.loc[indices, "customerID"].tolist() for indices in parts.values()]
        self.assertEqual(len(set().union(*all_ids)), sum(map(len, all_ids)))
        train = clean_features(self.data.loc[parts["train"]])
        pipe = self.model["pipeline"]
        scaler = pipe.named_steps["prepare"].named_transformers_["numeric"]
        np.testing.assert_allclose(scaler.mean_, train[["tenure", "MonthlyCharges", "TotalCharges"]].mean())
        self.assertTrue(set(FEATURES).isdisjoint(["customerID","Churn","gender","SeniorCitizen","Partner","Dependents"]))

    def test_cleaning_preserves_new_subscribers(self):
        blanks = self.data[self.data.TotalCharges.str.strip().eq("")]
        self.assertEqual(len(blanks), 11)
        self.assertTrue(clean_features(blanks).TotalCharges.eq(0).all())
        with self.assertRaises(ValueError):
            clean_features(blanks.assign(tenure=10))
        with self.assertRaises(ValueError):
            clean_features(self.data.head(1).assign(MonthlyCharges="oops"))
        with self.assertRaises(ValueError):
            clean_features(self.data.head(1).assign(Contract="???"))
        with self.assertRaises(ValueError):
            clean_features(self.data.head(1).drop(columns="Contract"))

    def test_reloaded_pipeline_on_original_holdout(self):
        expected = pd.read_csv(RESULTS / "holdout.csv")
        source = self.data.loc[split_ids(self.data)["test"]]
        self.assertEqual(source.customerID.tolist(), expected.customerID.tolist())
        pipe = self.model["pipeline"]
        one = pipe.predict_proba(source)[:, 1]
        np.testing.assert_allclose(one, expected.score, rtol=0, atol=1e-14)
        np.testing.assert_array_equal(one, pipe.predict_proba(source.assign(Churn="No", customerID="hidden"))[:,1])
        y = source.Churn.eq("Yes")
        flag = one >= self.model["threshold"]
        best = self.metrics["test"][self.model["name"]]
        self.assertAlmostEqual(average_precision_score(y,one), best["ap"])
        self.assertEqual(confusion_matrix(y,flag).ravel().tolist(), [best[k] for k in ("tn","fp","fn","tp")])

    def test_streamlit_scores_and_views(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.metric)
        app.button(key="load_example").click().run()
        before = app.metric[0].value
        app.selectbox(key="Contract").set_value("Two year").run()
        selected_score = app.metric[0].value
        self.assertNotEqual(selected_score, before)
        app.sidebar.radio[0].set_value("Kiểm chứng mô hình").run()
        self.assertFalse(app.exception)
        self.assertEqual(int(app.metric[0].value), self.metrics["validation"][self.model["name"]]["alerts"])
        app.sidebar.slider[0].set_value(90).run()
        self.assertLess(int(app.metric[0].value), 728)
        app.sidebar.radio[0].set_value("Dự báo một thuê bao").run()
        self.assertEqual(app.selectbox(key="Contract").value, "Two year")
        self.assertEqual(app.metric[0].value, selected_score)
        app.sidebar.radio[0].set_value("Chấm điểm từ CSV").run()
        self.assertFalse(app.exception)

    def test_new_customer_and_reset(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        inputs = dict(tenure=23, MonthlyCharges=68.19, TotalCharges=1482.37,
                      Contract="One year", PaymentMethod="Mailed check", PaperlessBilling="Yes",
                      PhoneService="No", InternetService="No")
        for key, value in inputs.items():
            widget = app.number_input if isinstance(value, (float, int)) else app.selectbox
            widget(key=key).set_value(value)
        app.run()
        self.assertFalse(app.exception)
        row = {**inputs, **dict.fromkeys(ADDONS, "No internet service"), "MultipleLines": "No phone service"}
        score = self.model["pipeline"].predict_proba(pd.DataFrame([row]))[0, 1]
        self.assertEqual(app.metric[0].value, f"{score:.1%}".replace(".", ","))
        next(button for button in app.button if button.label == "Nhập thuê bao mới").click().run()
        self.assertFalse(app.metric)
        self.assertIsNone(app.number_input(key="tenure").value)
        self.assertIsNone(app.selectbox(key="Contract").value)


if __name__ == "__main__":
    unittest.main()

