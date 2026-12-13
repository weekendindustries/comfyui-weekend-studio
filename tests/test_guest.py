"""The GUEST bridge (0.5.0, owner 2026-12-12: an iPad joins a ComfyUI used without an account): a guest hub
of its own asked for when there's none, the code said with every hello, a join question shown until it's
answered, expires or the socket goes, and a key the relay forgets replaced by a new hub."""
import asyncio
import os
import tempfile
import unittest

from weekend_studio.bridge import ApiError, Bridge
from weekend_studio.credentials import Credentials
from weekend_studio.local_code import code_hash
from weekend_studio.store import WorkflowStore
from tests.helpers import fx
from tests.test_bridge import FakeApi, FakeComfy, FakeRunner, FakeTransport, until

GUEST_KEY = "guest-key-1"


class GuestApi(FakeApi):
    def __init__(self):
        super().__init__()
        self.starts = 0

    async def start(self, name):
        self.starts += 1
        return {"machineToken": f"guest-key-{self.starts}", "machineId": "g-m1", "name": name, "guest": True}


class GuestBridgeTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorkflowStore(os.path.join(self.tmp.name, "store"))
        self.store.publish("Portrait", fx("txt2img.api.json"))
        self.creds = Credentials(os.path.join(self.tmp.name, "guest.json"))
        self.api, self.transport = GuestApi(), FakeTransport()
        self.code = ["ABCD-EFGH-JKMN"]
        self.told = []
        self.clock = [0.0]
        self.bridge = Bridge(store=self.store, runner=FakeRunner(), comfy=FakeComfy(), api=self.api, transport=self.transport,
                             credentials=self.creds, version="0.5.0", machine_name="Studio PC", time_scale=0.001,
                             clock=lambda: self.clock[0],
                             start=lambda: self.api.start("Studio PC"),
                             code_hash=lambda: code_hash(self.code[0]), on_join=self.told.append)
        self.task = asyncio.ensure_future(self.bridge.run_forever())

    async def asyncTearDown(self):
        self.bridge.stop()
        for c in self.transport.conns:
            await c.close()
        await asyncio.wait_for(self.task, 2)
        self.tmp.cleanup()

    async def hello(self):
        await until(lambda: self.transport.conns and self.transport.conns[-1].of("hello"))
        return self.transport.conns[-1]

    async def test_starts_its_own_guest_hub_and_says_the_code(self):
        conn = await self.hello()
        self.assertEqual(self.api.starts, 1)
        self.assertEqual(self.creds.load()["machineToken"], GUEST_KEY, "the key is kept, so the hub stays the same")
        hello = conn.of("hello")[0]
        self.assertEqual(hello["codeHash"], code_hash("ABCD-EFGH-JKMN"))
        self.assertNotIn("ABCDEFGHJKMN", str(hello), "the code itself never leaves")
        # The same as the relay's (workers/comfy-bridge/test/guest.workerd.test.mjs).
        self.assertEqual(code_hash("abcd efgh jkmn"), "7bf05bc5b03c520a33a39222680c6a4a36b14b8870cbef9f543907a9544fca57")
        self.assertIsNone(code_hash("ABCD-EFGH"))

        # A new address on the network → a new code → hello again; the same code → nothing.
        await self.bridge.code_changed()
        self.assertEqual(len(conn.of("hello")), 1)
        self.code[0] = "ZZZZ-EFGH-JKMN"
        await self.bridge.code_changed()
        self.assertEqual(conn.of("hello")[-1]["codeHash"], code_hash("ZZZZ-EFGH-JKMN"))

    async def test_a_join_is_asked_and_answered(self):
        conn = await self.hello()
        conn.push({"t": "join-request", "requestId": "r1", "name": "iPad\u0007"})
        await until(lambda: self.bridge.status().get("joins"))
        self.assertEqual(self.bridge.status()["joins"], [{"requestId": "r1", "name": "iPad", "expiresIn": 180}])
        self.assertEqual(self.told[-1][0]["requestId"], "r1", "ComfyUI is told, for the question to show")
        self.assertFalse(await self.bridge.answer_join("nope", True))
        self.assertTrue(await self.bridge.answer_join("r1", True))
        self.assertEqual(conn.of("join-answer"), [{"t": "join-answer", "requestId": "r1", "allow": True}])
        self.assertNotIn("joins", self.bridge.status())
        self.assertEqual(self.told[-1], [])
        self.assertFalse(await self.bridge.answer_join("r1", True), "once")

    async def test_questions_expire_close_and_are_capped(self):
        conn = await self.hello()
        for i in range(5):
            conn.push({"t": "join-request", "requestId": f"r{i}", "name": f"Device {i}"})
        await until(lambda: len(self.bridge.status().get("joins", [])) == 3)
        await asyncio.sleep(0.02)
        self.assertEqual(len(self.bridge.status()["joins"]), 3, "at most three at once")
        conn.push({"t": "join-closed", "requestId": "r0"})   # answered in another tab
        await until(lambda: len(self.bridge.status().get("joins", [])) == 2)
        self.clock[0] += 181
        self.assertNotIn("joins", self.bridge.status(), "three minutes, then gone")
        self.assertFalse(await self.bridge.answer_join("r1", True))

    async def test_the_socket_going_drops_the_questions(self):
        conn = await self.hello()
        conn.push({"t": "join-request", "requestId": "r1", "name": "iPad"})
        await until(lambda: self.bridge.status().get("joins"))
        await conn.close(1006)
        await until(lambda: "joins" not in self.bridge.status())
        self.assertEqual(self.told[-1], [])

    async def test_a_key_the_relay_forgot_becomes_a_new_hub(self):
        await self.hello()
        self.api.token_error = ApiError(401, "machine_unknown")
        await self.transport.conns[-1].close(4401)
        await until(lambda: self.creds.load() is None)
        self.api.token_error = None
        await until(lambda: len(self.transport.conns) >= 2 and self.transport.conns[-1].of("hello"))
        self.assertGreaterEqual(self.api.starts, 2)
        self.assertNotEqual(self.creds.load()["machineToken"], GUEST_KEY, "a new guest hub")

    async def test_an_account_bridge_ignores_join_requests(self):
        b = Bridge(store=self.store, runner=FakeRunner(), comfy=FakeComfy(), api=FakeApi(), transport=FakeTransport(),
                   credentials=self.creds, version="0.5.0")
        await b.handle({"t": "join-request", "requestId": "r1", "name": "iPad"})
        self.assertNotIn("joins", b.status())


if __name__ == "__main__":
    unittest.main()
