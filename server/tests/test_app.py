import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from server.app import create_app

ESSAY = "الشبكات هي أساس الاتصال بين الأجهزة. البروتوكول يحدد طريقة تبادل البيانات بين الطرفين."
COPY = "الشبكات أساس الاتصال بين الاجهزه. البروتوكول بيحدد طريقه تبادل البيانات بين الطرفين."
OTHER = "قواعد البيانات بتنظم تخزين المعلومات في جداول مترابطة والاستعلامات بتسحب اللي محتاجه."


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_compare_flags_copy(self):
        response = self.client.post(
            "/compare",
            json={"mode": "text", "documents": [{"name": "a", "text": ESSAY}, {"name": "b", "text": COPY}]},
        )
        body = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(body["results"][0]["containment"], 0.5)

    def test_compare_separates_unrelated(self):
        response = self.client.post(
            "/compare",
            json={"mode": "text", "documents": [{"name": "a", "text": ESSAY}, {"name": "c", "text": OTHER}]},
        )
        self.assertEqual(response.get_json()["flagged"], 0)

    def test_needs_two_documents(self):
        response = self.client.post("/compare", json={"documents": [{"name": "a", "text": ESSAY}]})
        self.assertEqual(response.status_code, 400)

    def test_rejects_unknown_mode(self):
        response = self.client.post(
            "/compare",
            json={"mode": "sql", "documents": [{"name": "a", "text": ESSAY}, {"name": "b", "text": COPY}]},
        )
        self.assertEqual(response.status_code, 400)

    def test_empty_documents_rejected(self):
        response = self.client.post(
            "/compare",
            json={"documents": [{"name": "a", "text": "  "}, {"name": "b", "text": " "}]},
        )
        self.assertEqual(response.status_code, 400)

    def test_code_mode_detects_rename(self):
        left = 'def total_price(items):\n    total = 0\n    for item in items:\n        total = total + item["price"]\n    return total\n'
        right = 'def sum_costs(rows):\n    result = 0\n    for row in rows:\n        result = result + row["cost"]\n    return result\n'
        response = self.client.post(
            "/compare",
            json={"mode": "code", "documents": [{"name": "a.py", "text": left}, {"name": "b.py", "text": right}]},
        )
        self.assertGreaterEqual(response.get_json()["results"][0]["containment"], 0.8)

    def test_compare_files_upload(self):
        import io

        data = {
            "mode": "text",
            "files": [(io.BytesIO(ESSAY.encode("utf-8")), "a.txt"), (io.BytesIO(COPY.encode("utf-8")), "b.txt")],
        }
        response = self.client.post("/compare-files", data=data, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["documents"], 2)

    def test_compare_files_needs_two(self):
        import io

        data = {"mode": "text", "files": [(io.BytesIO(ESSAY.encode("utf-8")), "a.txt")]}
        response = self.client.post("/compare-files", data=data, content_type="multipart/form-data")
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
