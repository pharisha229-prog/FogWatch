import sqlite3, sys, threading, unittest
from pathlib import Path
ROOT = Path(__file__).parents[2]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
from database.store import Store
from local.devauth import AuthError, DevAuth
from local.devstore import LocalTable


def make():
    conn, lock = sqlite3.connect(":memory:", check_same_thread=False), threading.RLock()
    return DevAuth(conn, lock), Store(LocalTable(conn, "s", "routeId", lock), LocalTable(conn, "h", "historyId", lock), key_eq=lambda u: u)


ROUTE = {"origin": {"label": "A", "coords": [77.5, 11.0]}, "destination": {"label": "B", "coords": [76.7, 11.4]}, "travelMode": "car"}


class LocalTests(unittest.TestCase):
    def test_auth(self):
        auth, _ = make()
        auth.register("A@x.com", "long-password-1")
        sub = auth.verify(auth.login("a@x.com", "long-password-1"))
        self.assertTrue(sub)
        for bad in (("a@x.com", "wrong-password-1"), ("none@x.com", "long-password-1")):
            with self.assertRaises(AuthError):
                auth.login(*bad)
        with self.assertRaises(AuthError):
            auth.register("b@x.com", "short")
        self.assertIsNone(auth.verify(auth.token("x") + "0"))

    def test_login_is_rate_limited(self):
        auth, _ = make()
        auth.register("a@x.com", "long-password-1")
        for _ in range(5):
            with self.assertRaises(AuthError):
                auth.login("a@x.com", "bad-password-123")
        with self.assertRaises(AuthError) as ctx:
            auth.login("a@x.com", "long-password-1")
        self.assertEqual(ctx.exception.status, 429)

    def test_store_pages_and_isolation(self):
        _, store = make()
        for _ in range(25):
            store.save_route("u1", ROUTE)
        first = store.list_saved("u1")
        self.assertEqual((len(first["items"]), bool(first["nextToken"])), (20, True))
        self.assertEqual(len(store.list_saved("u1", first["nextToken"])["items"]), 5)
        with self.assertRaises(ValueError):
            store.list_saved("u2", first["nextToken"])
        item = first["items"][0]
        self.assertFalse(store.delete_route("u2", item["routeId"]))
        self.assertTrue(store.delete_route("u1", item["routeId"]))
        self.assertEqual(item["origin"]["coords"], [77.5, 11])

    def test_history_newest_first(self):
        _, store = make()
        for n in range(3):
            store.add_history("u1", {**ROUTE, "riskSummary": {"HIGH": n}})
        self.assertEqual([h["riskSummary"]["HIGH"] for h in store.list_history("u1")["items"]], [2, 1, 0])


if __name__ == "__main__":
    unittest.main()
