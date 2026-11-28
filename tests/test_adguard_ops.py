"""Tests for the adguard-ops report script: a fake AdGuard Home on loopback, no real network.

Every address below is from a documentation range, every name under .example.
"""
import ast
import base64
import http.server
import importlib.util
import json
import socketserver
import subprocess
import sys
import tempfile
import threading
import tracemalloc
import unittest
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "adguard-ops"
SCRIPT = SKILL / "scripts" / "adguard_report.py"

USER = "reader"
PASSWORD = "pw-SENTINEL-7f3a"
SECRETS = (PASSWORD, base64.b64encode(PASSWORD.encode()).decode().rstrip("="),
           base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode().rstrip("="))
HIDDEN = "hidden-sentinel.example"
SHOWN = "sensor.vendor.example"
VIS_IP = "192.0.2.10"
HID_IP = "192.0.2.20"
UPSTREAM = "198.51.100.53:53"
BASE_CONFIG = f"detail_classes iot\nclient {VIS_IP} iot\n"
NOW = datetime.now(timezone.utc).replace(microsecond=0)


def stamp(ago_s: float) -> str:
    return (NOW - timedelta(seconds=ago_s)).strftime("%Y-%m-%dT%H:%M:%S.%f") + "Z"


def entry(client=VIS_IP, domain=SHOWN, ago=60, status="NOERROR", reason="NotFilteredNotFound", upstream=UPSTREAM,
          cached=False, elapsed="12.5", qtype="A", client_id=None, name="", rules=None, time=None):
    item = {"client": client, "question": {"name": domain, "type": qtype, "class": "IN"},
            "time": time or stamp(ago), "status": status, "reason": reason, "upstream": upstream,
            "cached": cached, "elapsedMs": elapsed, "rules": [{"text": r, "filter_list_id": 0} for r in rules or []],
            "client_info": {"name": name, "disallowed": False, "disallowed_rule": "", "whois": {}}}
    if client_id:
        item["client_id"] = client_id
    return item


class Fake:
    """A loopback HTTP server answering the AdGuard endpoints and recording every request."""

    def __init__(self, test, entries=(), **overrides):
        self.requests = []
        self.entries = list(entries)
        self.routes = {
            "/control/status": {"version": "v0.107.50", "running": True, "protection_enabled": True},
            "/control/stats": {"time_units": "hours", "dns_queries": [1] * 24, "avg_processing_time": 0.025,
                               "top_queried_domains": [{HIDDEN: 900}], "top_blocked_domains": [{HIDDEN: 100}],
                               "top_clients": [{HID_IP: 900}],
                               "top_upstreams_responses": [{UPSTREAM: 42}],
                               "top_upstreams_avg_time": [{UPSTREAM: 0.031}]},
            "/control/clients": {"clients": None, "auto_clients": []},
            "/control/filtering/status": {"enabled": True, "user_rules": []},
            "/control/querylog/config": {"enabled": True, "interval": 86400000, "anonymize_client_ip": False,
                                         "ignored": []},
            "/control/querylog": self.one_page,
        }
        for key, value in overrides.items():
            self.routes["/control/" + key.replace("__", "/")] = value
        fake = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def handle_any(self):
                parts = urllib.parse.urlsplit(self.path)
                query = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
                fake.requests.append((self.command, parts.path, query, dict(self.headers)))
                route = fake.routes.get(parts.path, (404, b"not found", {}))
                if callable(route):
                    route = route(query)
                if not isinstance(route, tuple):
                    route = (200, route, {})
                status, body, headers = route
                if not isinstance(body, bytes):
                    body = json.dumps(body).encode()
                try:
                    self.send_response(status)
                    for key, value in headers.items():
                        self.send_header(key, value)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            do_GET = do_POST = do_PUT = do_DELETE = do_CONNECT = handle_any

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        test.addCleanup(self.server.server_close)
        test.addCleanup(self.server.shutdown)

    def one_page(self, query):
        if query.get("older_than"):
            return {"data": [], "oldest": ""}
        data = sorted(self.entries, key=lambda e: e["time"], reverse=True)
        return {"data": data, "oldest": data[-1]["time"] if data else ""}

    def paths(self):
        return [r[1] for r in self.requests]


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def env_file(self, url, text=None) -> Path:
        path = self.tmp / "env"
        path.write_text(text if text is not None else
                        f"ADGUARD_URL={url}\nADGUARD_USER={USER}\nADGUARD_PASS={PASSWORD}\n", encoding="utf-8")
        return path

    def script(self, *args, extra_env=None, stdin_script=False):
        env = {"HOME": str(self.tmp), "PATH": "/usr/bin:/bin"}
        env.update(extra_env or {})
        if stdin_script:
            command, source = [sys.executable, "-", *args], SCRIPT.read_text(encoding="utf-8")
        else:
            command, source = [sys.executable, str(SCRIPT), *args], None
        return subprocess.run(command, input=source, capture_output=True, text=True, encoding="utf-8",
                              env=env, cwd=str(self.tmp), timeout=60)

    def live(self, fake, *args, config=BASE_CONFIG, **kwargs):
        argv = ["--env-file", str(self.env_file(fake.url))]
        if config is not None:
            argv += ["--config-b64", base64.b64encode(config.encode()).decode()]
        return self.script(*argv, *args, **kwargs)

    def snapshot(self, fake, *args, **kwargs):
        result = self.live(fake, "--json", *args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def text(self, fake, *args, **kwargs):
        result = self.live(fake, *args, **kwargs)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def save(self, name, data) -> Path:
        path = self.tmp / name
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return path

    def assert_no_secret(self, result):
        for secret in SECRETS:
            self.assertNotIn(secret, result.stdout)
            self.assertNotIn(secret, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def visible(self, snap):
        return snap["visible_clients"]["items"]


# --------------------------------------------------------------------------------------------- privacy

def leaky_world(test, **overrides):
    """One visible client and one hidden one that queries the sentinel in every way the report looks at."""
    entries = [entry(ago=100)]
    for i in range(12):
        entries.append(entry(HID_IP, HIDDEN, ago=600 + i * 60, status="SERVFAIL",
                             rules=[f"||{HIDDEN}^"]))
    entries += [entry(HID_IP, HIDDEN, ago=300 + i * 0.001, status="SERVFAIL") for i in range(10)]
    entries.append(entry(HID_IP, HIDDEN, ago=50, reason="FilteredBlackList", rules=[f"||{HIDDEN}^"]))
    entries[0]["answer"] = [{"type": "CNAME", "value": HIDDEN, "ttl": 1}]
    rules = [f"||{HIDDEN}^", f"! about {HIDDEN}", f"||{SHOWN}^"]
    overrides.setdefault("filtering__status", {"enabled": True, "user_rules": rules})
    return Fake(test, entries, **overrides)


class PrivacyTests(Base):
    def test_hidden_domain_is_absent_from_text_json_and_compare(self):
        fake = leaky_world(self)
        text = self.text(fake)
        raw = self.live(fake, "--json").stdout
        snap = json.loads(raw)
        old = self.save("old.json", snap)
        compare = self.script("--render", str(old), "--compare", str(old))
        live_compare = self.text(fake, "--compare", str(old))
        self.assertEqual(compare.returncode, 0, compare.stderr)
        for output in (text, raw, compare.stdout, live_compare):
            self.assertNotIn("hidden-sentinel", output)
        self.assertIn(SHOWN, text)
        self.assertEqual(self.visible(snap), [VIS_IP])
        hidden = next(c for c in snap["clients"]["items"] if c["ip"] == HID_IP)
        self.assertFalse(hidden["detail"])
        self.assertEqual(hidden["total"], 23)

    def assert_hidden(self, snap):
        self.assertEqual(self.visible(snap), [])
        self.assertEqual(snap["details"]["items"], [])
        self.assertNotIn(SHOWN, json.dumps(snap))

    def test_no_config_means_no_domain_detail(self):
        fake = Fake(self, [entry()])
        snap = self.snapshot(fake, config=None)
        self.assert_hidden(snap)
        self.assertFalse(snap["coverage"]["config_loaded"])

    def test_client_matching_no_rule_is_hidden(self):
        fake = Fake(self, [entry()])
        self.assert_hidden(self.snapshot(fake, config=f"detail_classes iot\nclient {HID_IP} iot\n"))

    def test_class_outside_detail_classes_is_hidden(self):
        fake = Fake(self, [entry()])
        self.assert_hidden(self.snapshot(fake, config=f"detail_classes iot\nclient {VIS_IP} person\n"))

    def test_every_matching_rule_must_be_a_detail_class(self):
        fake = Fake(self, [entry()])
        for config in (f"detail_classes iot\nclient 192.0.2.0/24 iot\nclient {VIS_IP} person\n",
                       f"detail_classes iot\nclient 192.0.2.0/24 person\nclient {VIS_IP} iot\n"):
            with self.subTest(config=config):
                self.assert_hidden(self.snapshot(fake, config=config))

    def test_persistent_client_ip_and_cidr_ids_grant_detail(self):
        for ids in ([VIS_IP], ["192.0.2.0/28"], ["aa:bb:cc:dd:ee:ff", VIS_IP]):
            with self.subTest(ids=ids):
                fake = Fake(self, [entry()], clients={"clients": [{"name": "Hall sensor", "ids": ids}]})
                snap = self.snapshot(fake, config="detail_classes iot\npersistent Hall sensor iot\n")
                self.assertEqual(self.visible(snap), [VIS_IP])
                self.assertEqual(snap["clients"]["items"][0]["name"], "Hall sensor")

    def test_persistent_rule_blocks_a_cidr_grant(self):
        fake = Fake(self, [entry()], clients={"clients": [{"name": "laptop", "ids": [VIS_IP]}]})
        self.assert_hidden(self.snapshot(
            fake, config="detail_classes iot\nclient 192.0.2.0/24 iot\npersistent laptop person\n"))

    def test_runtime_names_and_client_ids_never_grant_detail(self):
        clients = {"clients": [{"name": "tv", "ids": ["living-tv", "aa:bb:cc:dd:ee:ff"]}],
                   "auto_clients": [{"ip": VIS_IP, "name": "tv", "source": "DHCP"}]}
        fake = Fake(self, [entry(name="tv", client_id="living-tv")], clients=clients)
        self.assert_hidden(self.snapshot(fake, config="detail_classes tv\npersistent tv tv\n"))

    def test_hidden_persistent_name_or_client_id_in_the_log_revokes_a_grant(self):
        clients = {"clients": [{"name": "phone", "ids": [HID_IP, "aa:bb:cc:dd:ee:ff", "my-phone"]}]}
        config = "detail_classes iot\nclient 192.0.2.0/24 iot\npersistent phone person\n"
        control = Fake(self, [entry(ago=10)], clients=clients)
        self.assertEqual(self.visible(self.snapshot(control, config=config)), [VIS_IP])
        for extra in ({"name": "phone"}, {"client_id": "My-Phone"}):
            with self.subTest(extra=extra):
                fake = Fake(self, [entry(ago=10), entry(ago=20, **extra)], clients=clients)
                self.assert_hidden(self.snapshot(fake, config=config))

    def test_an_unresolved_non_detail_persistent_rule_switches_class_detail_off(self):
        config = f"detail_classes iot\nclient {VIS_IP} iot\npersistent laptop person\n"
        cases = {"null": {"clients": None}, "empty": {"clients": []}, "no key": {},
                 "renamed": {"clients": [{"name": "laptop 2", "ids": [HID_IP]}]},
                 "mac and client id only": {"clients": [{"name": "laptop", "ids": ["aa:bb:cc:dd:ee:ff", "lap"]}]},
                 "no ids": {"clients": [{"name": "laptop", "ids": []}]}}
        rules = {"enabled": True, "user_rules": [f"||{SHOWN}^", f"||{SHOWN}^$client={VIS_IP}"]}
        for label, clients in cases.items():
            with self.subTest(label=label):
                fake = Fake(self, [entry()], clients=clients, filtering__status=rules)
                snap = self.snapshot(fake, config=config)
                self.assert_hidden(snap)
                self.assertTrue(any("class-based detail is off" in w and "laptop" in w
                                    for w in snap["coverage"]["warnings"]))
                self.assertIn(SHOWN, self.text(fake, "--client", VIS_IP, config=config))

    def test_an_unresolved_detail_class_rule_only_warns(self):
        fake = Fake(self, [entry()])
        snap = self.snapshot(fake, config=BASE_CONFIG + "persistent ghost iot\n")
        self.assertEqual(self.visible(snap), [VIS_IP])
        self.assertTrue(any("ghost" in w for w in snap["coverage"]["warnings"]))

    def test_a_runtime_name_of_a_hidden_persistent_client_revokes_a_grant(self):
        clients = {"clients": [{"name": "phone", "ids": [HID_IP]}],
                   "auto_clients": [{"ip": VIS_IP, "name": "phone", "source": "ARP"},
                                    {"ip": VIS_IP, "name": "other", "source": "rDNS"}]}
        fake = Fake(self, [entry(), entry("192.0.2.11", "control.example")], clients=clients)
        config = "detail_classes iot\nclient 192.0.2.0/24 iot\npersistent phone person\n"
        snap = self.snapshot(fake, config=config)
        self.assertEqual(self.visible(snap), ["192.0.2.11"])
        self.assertNotIn(SHOWN, json.dumps(snap))

    def test_anonymised_looking_addresses_never_get_class_detail(self):
        # AdGuard zeroes the last 2 bytes (IPv4) or 10 bytes (IPv6); entries logged that way stay in the log.
        masked = ["198.51.0.0", "2001:db8:1::"]
        plain = ["198.51.100.0", "198.51.0.7", "2001:db8:1:0:1::", "2001:db8:1::7"]
        entries = [entry(ip, f"d{i}.example") for i, ip in enumerate(masked + plain)]
        config = "detail_classes iot\nclient 198.51.0.0/16 iot\nclient 2001:db8::/32 iot\n"
        snap = self.snapshot(Fake(self, entries), config=config)
        self.assertEqual(len(self.visible(snap)), len(plain))
        for i in range(len(masked)):
            self.assertNotIn(f"d{i}.example", json.dumps(snap))

    def test_anonymized_or_unreadable_log_config_disables_all_detail(self):
        good = {"enabled": True, "interval": 86400000, "ignored": []}
        cases = {"anonymized": dict(good, anonymize_client_ip=True), "missing field": good,
                 "not a bool": dict(good, anonymize_client_ip="false"), "404": (404, b"nope", {}),
                 "500": (500, b"nope", {}), "bad json": (200, b"<html>", {}), "list": []}
        for label, route in cases.items():
            with self.subTest(label=label):
                fake = Fake(self, [entry()], querylog__config=route)
                self.assert_hidden(self.snapshot(fake))
                text = self.text(fake, "--client", VIS_IP)
                self.assertNotIn(SHOWN, text)
                self.assertIn("domain detail disabled", text)

    def test_named_client_gets_detail_by_ip_or_persistent_name(self):
        clients = {"clients": [{"name": "Work laptop", "ids": [HID_IP]}]}
        fake = Fake(self, [entry(HID_IP, HIDDEN)], clients=clients)
        self.assertNotIn(HIDDEN, self.text(fake))
        for ident in (HID_IP, "Work laptop"):
            with self.subTest(ident=ident):
                self.assertIn(HIDDEN, self.text(fake, "--client", ident))
                self.assertIn(HIDDEN, self.text(fake, "--client", ident, config=None))

    def test_named_runtime_name_does_not_grant(self):
        fake = Fake(self, [entry(HID_IP, HIDDEN, name="laptop", client_id="laptop")],
                    clients={"clients": [], "auto_clients": [{"ip": HID_IP, "name": "laptop"}]})
        text = self.text(fake, "--client", "laptop")
        self.assertNotIn(HIDDEN, text)
        self.assertIn("--client laptop", text)

    def test_json_with_client_is_refused_before_any_request(self):
        fake = Fake(self, [entry()])
        result = self.live(fake, "--json", "--client", VIS_IP)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(fake.requests, [])

    def test_only_rules_matching_visible_domains_and_visible_scopes_are_shown(self):
        shown = [f"||{SHOWN}^", "||vendor.example^$important", f"||vendor.example^$client={VIS_IP}",
                 f"@@||sensor.*.example^$dnstype=A", f"0.0.0.0 {SHOWN}", SHOWN, "||vendor.example^$client='sensor'"]
        withheld = [
            f"||{HIDDEN}^", f"! {SHOWN} and {HIDDEN}", f"/(sensor.vendor|{HIDDEN})/",
            f"0.0.0.0 {SHOWN} {HIDDEN}", f"0.0.0.0 {SHOWN} # {HIDDEN}", f"||{SHOWN}^$denyallow={HIDDEN}",
            f"||{SHOWN}^$dnsrewrite=NOERROR;CNAME;{HIDDEN}", f"||vendor.example^$client={HID_IP}",
            f"||vendor.example^$client=~{HID_IP}", f"||vendor.example^$client={VIS_IP}|{HID_IP}",
            "||vendor.example^$client=192.0.2.0/24", "||vendor.example^$client='laptop'",
            "||vendor.example^$client=unknown-name", "||other.example^", "||nsor.vendor.example^",
        ]
        clients = {"clients": [{"name": "sensor", "ids": [VIS_IP]}, {"name": "laptop", "ids": [HID_IP]}]}
        fake = Fake(self, [entry(rules=[f"||{SHOWN}^"]), entry(HID_IP, HIDDEN, rules=[f"||{SHOWN}^"])],
                    clients=clients, filtering__status={"enabled": True, "user_rules": shown + withheld})
        rules = self.snapshot(fake, "--top", "30")["rules"]
        self.assertEqual([r["rule"] for r in rules["shown"]["items"]], shown)
        first = rules["shown"]["items"][0]
        self.assertEqual((first["hits"], first["clients"]), (1, [VIS_IP]))   # hidden clients' hits are not counted
        self.assertEqual(rules["total"], len(shown) + len(withheld) - 1)     # the comment line is not a rule

    def test_rule_scoped_to_a_visible_persistent_name_with_spaces_is_shown(self):
        rule = "||vendor.example^$client='Hall sensor'"
        fake = Fake(self, [entry()], clients={"clients": [{"name": "Hall sensor", "ids": [VIS_IP]}]},
                    filtering__status={"enabled": True, "user_rules": [rule, rule + f" # {HIDDEN}"]})
        shown = self.snapshot(fake)["rules"]["shown"]["items"]
        self.assertEqual([r["rule"] for r in shown], [rule])

    def range_world(self):
        """A persistent client for a whole range, with differently identified other clients inside it."""
        clients = {"clients": [{"name": "lan", "ids": ["192.0.2.0/24"]}, {"name": "phone", "ids": [HID_IP]},
                               {"name": "tablet", "ids": ["aa:bb:cc:dd:ee:ff"]},
                               {"name": "kid", "ids": ["kid-id"]}, {"name": "secret", "ids": ["192.0.2.99"]}],
                   "auto_clients": [{"ip": "192.0.2.60", "name": "secret"}]}
        entries = [entry(VIS_IP, "plain.example", name="lan"), entry(HID_IP, "phone.example"),
                   entry("192.0.2.30", "ruled.example", name="lan"),
                   entry("192.0.2.40", "tablet.example", name="tablet"),
                   entry("192.0.2.50", "kid.example", client_id="kid-id"),
                   entry("192.0.2.60", "runtime.example")]
        rules = ["||plain.example^$client=lan"]
        fake = Fake(self, entries, clients=clients, filtering__status={"enabled": True, "user_rules": rules})
        config = "detail_classes iot\nclient 192.0.2.30 person\npersistent secret person\n"
        return fake, config

    def test_naming_a_range_client_does_not_expose_hidden_clients_inside_it(self):
        fake, config = self.range_world()
        text = self.text(fake, "--client", "lan", config=config)
        self.assertIn("plain.example", text)
        for hidden in ("phone", "ruled", "tablet", "kid", "runtime"):
            self.assertNotIn(hidden + ".example", text)
        self.assertNotIn("$client=lan", text)       # the scope covers hidden clients

    def test_hidden_clients_inside_a_range_can_still_be_named(self):
        fake, config = self.range_world()
        for ident, domain in (("phone", "phone"), (HID_IP, "phone"), ("192.0.2.30", "ruled"),
                              ("192.0.2.40", "tablet"), ("192.0.2.50", "kid"), ("192.0.2.60", "runtime")):
            with self.subTest(ident=ident):
                self.assertIn(domain + ".example", self.text(fake, "--client", ident, config=config))
        text = self.text(fake, "--client", "lan", "--client", "tablet", config=config)
        self.assertIn("tablet.example", text)
        self.assertNotIn("kid.example", text)

    def test_a_range_scope_is_shown_when_nothing_inside_it_is_hidden(self):
        rule = "||plain.example^$client=lan"
        fake = Fake(self, [entry(VIS_IP, "plain.example")],
                    clients={"clients": [{"name": "lan", "ids": ["192.0.2.0/24"]}]},
                    filtering__status={"enabled": True, "user_rules": [rule]})
        self.assertIn(rule, self.text(fake, "--client", "lan", config=None))

    def test_error_clusters_and_periodic_series_use_visible_entries_only(self):
        entries = [entry(HID_IP, HIDDEN, ago=3600 + i * 60) for i in range(10)]
        entries += [entry(HID_IP, HIDDEN, ago=600, status="SERVFAIL") for _ in range(9)]
        snap = self.snapshot(Fake(self, entries))
        self.assertEqual(snap["errors"]["clusters"]["items"], [])
        self.assertEqual(snap["periodic"]["items"], [])
        self.assertEqual(snap["errors"]["errors"], 9)

    def test_compare_only_shows_series_of_clients_visible_in_both_snapshots(self):
        fake = Fake(self, [entry(ago=60 * i) for i in range(1, 9)])
        visible = self.snapshot(fake)
        hidden = self.snapshot(fake, config=None)
        a, b = self.save("a.json", visible), self.save("b.json", hidden)
        for new, old in ((a, b), (b, a)):
            result = self.script("--render", str(new), "--compare", str(old))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(SHOWN, result.stdout.split("Compare", 1)[1])


# --------------------------------------------------------------------------------- credentials and transport

class TransportTests(Base):
    def test_only_get_requests_with_basic_auth_and_no_secret_in_output(self):
        fake = Fake(self, [entry()])
        result = self.live(fake)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_no_secret(result)
        self.assertNotIn(fake.url, result.stdout)
        self.assertEqual({r[0] for r in fake.requests}, {"GET"})
        expected = "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
        self.assertEqual({r[3].get("Authorization") for r in fake.requests}, {expected})
        self.assertEqual(set(fake.paths()),
                         {"/control/status", "/control/stats", "/control/clients", "/control/filtering/status",
                          "/control/querylog/config", "/control/querylog"})
        self.assertEqual({r[2].get("limit") for r in fake.requests if r[1] == "/control/querylog"}, {"500"})

    def test_url_with_a_path_prefix(self):
        fake = Fake(self, [])
        result = self.script("--env-file", str(self.env_file(fake.url + "/adguard/")))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(fake.paths(), ["/adguard/control/status"])

    def test_one_request_on_401_or_403_and_nothing_echoed(self):
        for status in (401, 403):
            with self.subTest(status=status):
                body = f"denied {PASSWORD} {SECRETS[2]}".encode()
                fake = Fake(self, status=(status, body, {"X-Echo": SECRETS[2]}))
                result = self.live(fake)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(len(fake.requests), 1)
                self.assertIn(f"/control/status: HTTP {status}", result.stderr)
                self.assertNotIn("denied", result.stderr)
                self.assert_no_secret(result)

    def test_403_on_the_log_config_stops_the_run(self):
        fake = Fake(self, [entry()], querylog__config=(403, b"no", {}))
        result = self.live(fake)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(fake.paths()[-1], "/control/querylog/config")
        self.assertNotIn("/control/querylog", fake.paths()[:-1])

    def test_redirects_are_not_followed(self):
        other = Fake(self)
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                fake = Fake(self, status=(status, b"", {"Location": other.url + "/control/status"}))
                result = self.live(fake)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"HTTP {status}", result.stderr)
                self.assertNotIn(other.url, result.stderr)
                self.assertEqual(other.requests, [])
                self.assert_no_secret(result)

    def test_proxy_settings_are_ignored(self):
        proxy = Fake(self)
        fake = Fake(self, [entry()])
        env = {name: proxy.url for name in ("http_proxy", "HTTP_PROXY", "https_proxy", "ALL_PROXY", "all_proxy")}
        result = self.live(fake, extra_env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(proxy.requests, [])

    def test_oversized_response_is_refused(self):
        fake = Fake(self, status=(200, b'{"version":"' + b"a" * (21 * 1024 * 1024) + b'"}', {}))
        result = self.live(fake)
        self.assertEqual(result.returncode, 1)
        self.assertIn("/control/status", result.stderr)
        self.assertLess(len(result.stderr), 500)

    def test_failures_print_path_and_class_only(self):
        cases = {"bad json": (200, f"<html>{PASSWORD}".encode(), {}), "500": (500, PASSWORD.encode(), {}),
                 "wrong shape": [1, 2]}
        for label, route in cases.items():
            with self.subTest(label=label):
                result = self.live(Fake(self, stats=route))
                self.assertEqual(result.returncode, 1)
                self.assertIn("/control/stats", result.stderr)
                self.assertNotIn("html", result.stderr)
                self.assert_no_secret(result)

    def test_server_text_inside_an_exception_message_is_not_printed(self):
        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                self.request.recv(65536)
                self.request.sendall(f"{PASSWORD} {SECRETS[2]} server-text\r\n\r\n".encode())

        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        result = self.script("--env-file", str(self.env_file("http://127.0.0.1:%d" % server.server_address[1])))
        self.assertEqual(result.returncode, 1)
        self.assertIn("/control/status: BadStatusLine", result.stderr)
        self.assertNotIn("server-text", result.stderr)
        self.assert_no_secret(result)

    def test_connection_refused(self):
        fake = Fake(self)
        fake.server.shutdown()
        fake.server.server_close()
        result = self.live(fake)
        self.assertEqual(result.returncode, 1)
        self.assertIn("/control/status", result.stderr)
        self.assertNotIn("127.0.0.1", result.stderr)
        self.assert_no_secret(result)


class SetupTests(Base):
    def test_env_file_accepts_export_and_quotes_and_ignores_other_keys(self):
        fake = Fake(self, [entry()])
        path = self.env_file(None, f"# comment\nOTHER=$(touch pwned)\nexport ADGUARD_URL=\"{fake.url}\"\n"
                                   f"ADGUARD_USER='{USER}'\n  export  ADGUARD_PASS='{PASSWORD}'\n")
        result = self.script("--env-file", str(path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.tmp / "pwned").exists())
        self.assert_no_secret(result)

    def test_env_values_are_not_expanded(self):
        fake = Fake(self, [])
        path = self.env_file(None, f"ADGUARD_URL={fake.url}\nADGUARD_USER=$HOME\nADGUARD_PASS=a#b $c\n")
        self.script("--env-file", str(path))
        sent = fake.requests[0][3]["Authorization"].split()[1]
        self.assertEqual(base64.b64decode(sent).decode(), "$HOME:a#b $c")

    def test_default_env_file_and_config_come_from_the_home_directory(self):
        fake = Fake(self, [entry()])
        base = self.tmp / ".config" / "adguard-ops"
        base.mkdir(parents=True)
        (base / "env").write_text(self.env_file(fake.url).read_text())
        (base / "adguard-ops.conf").write_text(BASE_CONFIG)
        result = self.script("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.visible(json.loads(result.stdout)), [VIS_IP])

    def test_missing_env_file_or_keys_is_a_setup_error(self):
        missing = self.script("--env-file", str(self.tmp / "nope"))
        self.assertEqual(missing.returncode, 4)
        for text in (f"ADGUARD_URL=http://192.0.2.1\nADGUARD_PASS={PASSWORD}\n",
                     f"ADGUARD_USER={USER}\n{PASSWORD}\n", f"ADGUARD_PASS {PASSWORD}\n"):
            result = self.script("--env-file", str(self.env_file(None, text)))
            self.assertEqual(result.returncode, 4)
            self.assert_no_secret(result)

    def test_unsafe_urls_are_refused_without_being_printed(self):
        fake = Fake(self)
        host = fake.url[len("http://"):]
        for url in (f"http://u:{PASSWORD}@{host}", f"http://{PASSWORD}@{host}", f"{fake.url}/?t={PASSWORD}",
                    f"{fake.url}/#{PASSWORD}", f"{fake.url}?", f"ftp://{host}", f"file:///tmp/{PASSWORD}", host,
                    "http://", f"http://127.0.0.1:{PASSWORD}", f"http://[{PASSWORD}"):
            with self.subTest(url=url):
                result = self.script("--env-file", str(self.env_file(url)))
                self.assertEqual(result.returncode, 4, result.stderr)
                self.assert_no_secret(result)
                self.assertEqual(fake.requests, [])

    def test_bad_config_is_a_setup_error_before_any_request(self):
        fake = Fake(self)
        cases = ["nonsense 1\n", "client 192.0.2.300 iot\n", "client 192.0.2.5/24 iot\n", "client 192.0.2.5\n",
                 "client host.example iot\n", "persistent iot\n", "persistent phone person # mine\n",
                 "client 192.0.2.5 iot extra\n", "ssh_alias\n", "#" * (64 * 1024 + 1)]
        for config in cases:
            with self.subTest(config=config[:40]):
                result = self.live(fake, config=config)
                self.assertEqual(result.returncode, 4, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(fake.requests, [])

    def test_config_file_comments_and_claude_only_keys(self):
        fake = Fake(self, [entry("2001:db8::10")])
        path = self.save("c.conf", "# a comment\n\nssh_alias box\nenv_file ~/.config/adguard-ops/env\n"
                                   "detail_classes iot speaker\nclient 2001:db8::/64 speaker\n")
        result = self.script("--env-file", str(self.env_file(fake.url)), "--config", str(path), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.visible(json.loads(result.stdout)), ["2001:db8::10"])

    def test_config_sources_are_exclusive_and_must_be_readable(self):
        fake = Fake(self)
        both = self.live(fake, "--config", str(self.save("c.conf", BASE_CONFIG)))
        self.assertEqual(both.returncode, 2)
        env = str(self.env_file(fake.url))
        self.assertEqual(self.script("--env-file", env, "--config", str(self.tmp / "nope")).returncode, 4)
        self.assertEqual(self.script("--env-file", env, "--config-b64", "!!notbase64").returncode, 4)
        self.assertEqual(fake.requests, [])

    def test_usage_errors(self):
        snap = self.save("s.json", {"schema": 1})
        for argv in (["--hours", "0"], ["--max-entries", "200001"], ["--top", "31"], ["--max-clients", "0"],
                     ["--timeout", "0"], ["--cluster-threshold", "-1"], ["--bogus"],
                     ["--render", str(snap), "--json"], ["--render", str(snap), "--client", VIS_IP],
                     ["--json", "--compare", str(snap)]):
            with self.subTest(argv=argv):
                self.assertEqual(self.script(*argv).returncode, 2)


# ------------------------------------------------------------------------------------------------ pagination

class PaginationTests(Base):
    def paged(self, pages):
        """pages: list of (entries, oldest); served in order, the last one repeats."""
        served = []

        def route(query):
            data, oldest = pages[min(len(served), len(pages) - 1)]
            served.append(query.get("older_than"))
            return {"data": data, "oldest": oldest}

        return Fake(self, querylog=route), served

    def test_follows_oldest_and_continues_past_empty_pages_until_it_is_empty(self):
        offset = (NOW - timedelta(seconds=100)).astimezone(timezone(timedelta(hours=2))).isoformat()
        fake, served = self.paged([([entry(time=offset)], offset), ([], stamp(200)),
                                   ([entry(ago=300)], stamp(300)), ([], "")])
        coverage = self.snapshot(fake)["coverage"]
        self.assertEqual(served, [None, offset, stamp(200), stamp(300)])
        self.assertEqual((coverage["entries"], coverage["truncated"], coverage["stop_reason"]), (2, False, "end"))

    def test_stops_when_oldest_does_not_advance(self):
        for second in (stamp(100), stamp(50), "garbage"):
            with self.subTest(second=second):
                fake, served = self.paged([([entry(ago=100)], stamp(100)), ([], second)])
                coverage = self.snapshot(fake)["coverage"]
                self.assertEqual(len(served), 2)
                self.assertEqual((coverage["truncated"], coverage["stop_reason"]), (True, "stalled"))

    def test_nanoseconds_count_as_progress(self):
        base = (NOW - timedelta(seconds=100)).strftime("%Y-%m-%dT%H:%M:%S")
        fake, served = self.paged([([], base + ".000000002Z"), ([], base + ".000000001Z"), ([], "")])
        self.assertEqual(self.snapshot(fake)["coverage"]["stop_reason"], "end")
        self.assertEqual(len(served), 3)

    def test_stops_at_the_requested_hours_and_drops_older_entries(self):
        fake, served = self.paged([([entry(ago=60), entry(ago=7300)], stamp(7300)), ([], "")])
        coverage = self.snapshot(fake, "--hours", "2")["coverage"]
        self.assertEqual(len(served), 1)
        self.assertEqual((coverage["entries"], coverage["truncated"], coverage["stop_reason"]), (1, False, "window"))

    def test_max_entries_truncates(self):
        fake, served = self.paged([([entry(ago=i) for i in range(1, 6)], stamp(5)), ([], "")])
        coverage = self.snapshot(fake, "--max-entries", "3")["coverage"]
        self.assertEqual(len(served), 1)
        self.assertEqual((coverage["entries"], coverage["truncated"], coverage["stop_reason"]),
                         (3, True, "max_entries"))

    def test_a_log_that_ends_exactly_at_max_entries_is_not_truncated(self):
        fake, _ = self.paged([([entry(ago=1), entry(ago=2)], "")])
        coverage = self.snapshot(fake, "--max-entries", "2")["coverage"]
        self.assertFalse(coverage["truncated"])

    def test_page_cap(self):
        count = []

        def route(query):
            count.append(1)
            return {"data": [], "oldest": stamp(len(count) * 0.001)}

        coverage = self.snapshot(Fake(self, querylog=route), "--max-entries", "1")["coverage"]
        self.assertEqual((coverage["truncated"], coverage["stop_reason"]), (True, "page_cap"))
        self.assertLess(len(count), 200)

    def test_empty_log(self):
        coverage = self.snapshot(Fake(self, querylog={"data": None, "oldest": ""}))["coverage"]
        self.assertEqual(coverage["entries"], 0)
        self.assertTrue(any("short" in w for w in coverage["warnings"]))


# -------------------------------------------------------------------------------------------------- analysis

class AnalysisTests(Base):
    def test_coverage_and_service(self):
        fake = Fake(self, [entry(ago=60), entry(ago=3660)])
        snap = self.snapshot(fake)
        coverage = snap["coverage"]
        self.assertEqual(coverage["entries"], 2)
        self.assertEqual(coverage["duration_hours"], 1.0)
        self.assertEqual(coverage["retention_hours"], 24.0)
        self.assertTrue(coverage["config_loaded"])
        self.assertTrue(any("short" in w for w in coverage["warnings"]))
        self.assertEqual(snap["service"], {"version": "v0.107.50", "running": True, "protection_enabled": True,
                                           "filtering_enabled": True})

    def test_upstream_health(self):
        entries = [entry(ago=i, elapsed=str(i)) for i in range(1, 21)]
        entries += [entry(ago=30, cached=True, elapsed="9999")]
        entries += [entry(ago=31, status="SERVFAIL", elapsed="bad"), entry(ago=32, status="REFUSED", elapsed="nan")]
        entries += [entry(ago=33, reason="FilteredBlackList", upstream="")]
        upstream = self.snapshot(Fake(self, entries))["upstream"]
        self.assertEqual(upstream["stats_avg_processing_ms"], 25.0)
        self.assertEqual(upstream["stats_responses"]["items"], [{"upstream": UPSTREAM, "count": 42}])
        self.assertEqual(upstream["stats_avg_time_ms"]["items"], [{"upstream": UPSTREAM, "ms": 31.0}])
        self.assertEqual(upstream["log"]["items"], [{"upstream": UPSTREAM, "count": 22, "median_ms": 10.5,
                                                     "p95_ms": 19.0, "servfail": 1, "refused": 1}])
        self.assertAlmostEqual(upstream["cache_hit_ratio"], 1 / 23, places=3)

    def test_blocked_is_counted_apart_from_statuses(self):
        entries = [entry(ago=1), entry(ago=2, status="NXDOMAIN"), entry(ago=3, status="NXDOMAIN"),
                   entry(ago=4, status="NXDOMAIN", reason="FilteredBlackList")]
        errors = self.snapshot(Fake(self, entries))["errors"]
        self.assertEqual((errors["blocked"], errors["errors"]), (1, 2))
        self.assertEqual({s["status"]: (s["count"], s["rate"]) for s in errors["statuses"]["items"]},
                         {"NXDOMAIN": (2, 0.5), "NOERROR": (1, 0.25)})

    def test_adjacent_error_minutes_merge_into_one_cluster(self):
        minute = NOW.replace(second=0) - timedelta(minutes=30)

        def at(minutes, second):
            return (minute + timedelta(minutes=minutes, seconds=second)).strftime("%Y-%m-%dT%H:%M:%SZ")

        entries = [entry(time=at(0, i), status="SERVFAIL") for i in range(4)]
        entries += [entry(time=at(1, i), status="REFUSED") for i in range(3)]
        entries += [entry(time=at(5, i), status="SERVFAIL") for i in range(5)]
        entries += [entry(time=at(9, i), status="SERVFAIL") for i in range(2)]
        clusters = self.snapshot(Fake(self, entries), "--cluster-threshold", "2")["errors"]["clusters"]["items"]
        self.assertEqual([c["errors"] for c in clusters], [7, 5])
        first = clusters[0]
        self.assertEqual(first["minutes"], 2)
        self.assertEqual(first["clients"], 1)
        self.assertEqual(first["domains"]["items"], [{"domain": SHOWN, "count": 7}])
        self.assertEqual(first["upstreams"]["items"], [{"upstream": UPSTREAM, "count": 7}])
        self.assertEqual({s["status"]: s["count"] for s in first["statuses"]["items"]},
                         {"SERVFAIL": 4, "REFUSED": 3})

    def test_clients_are_capped_with_a_summed_remainder(self):
        entries = [entry("192.0.2.%d" % c, ago=c * 10 + i) for c in (1, 2, 3) for i in range(4 - c)]
        entries.append(entry("192.0.2.3", ago=500, status="SERVFAIL"))
        clients = self.snapshot(Fake(self, entries), "--max-clients", "1")["clients"]
        self.assertEqual([c["ip"] for c in clients["items"]], ["192.0.2.1"])
        self.assertEqual(clients["omitted"], 2)
        self.assertEqual(clients["remainder"], {"total": 4, "errors": 1, "blocked": 0})

    def test_a_named_client_is_listed_even_beyond_the_cap(self):
        entries = [entry(VIS_IP, ago=i) for i in range(1, 5)] + [entry(HID_IP, HIDDEN, ago=9)]
        text = self.text(Fake(self, entries), "--max-clients", "1", "--client", HID_IP)
        self.assertIn(HIDDEN, text)

    def test_per_client_detail(self):
        entries = [entry(ago=10), entry(ago=20), entry(ago=40, status="NXDOMAIN"),
                   entry(ago=50, reason="FilteredBlackList", qtype="AAAA"), entry(ago=60, domain="b.example")]
        snap = self.snapshot(Fake(self, entries), "--top", "2")
        queries = snap["details"]["items"][0]["queries"]
        self.assertEqual(queries["omitted"], 1)
        top = queries["items"][0]
        self.assertEqual((top["domain"], top["qtype"], top["count"], top["median_interval_s"], top["blocked"]),
                         (SHOWN, "A", 3, 15.0, 0))
        self.assertEqual({s["status"]: s["count"] for s in top["statuses"]["items"]}, {"NOERROR": 2, "NXDOMAIN": 1})

    def test_periodic_series(self):
        entries = [entry(domain="beat.example", ago=1000 - i * 60) for i in range(8)]
        entries += [entry(domain="beat.example", ago=1000 - i * 60 - 0.2) for i in range(8)]   # collapsed repeats
        entries += [entry(domain="few.example", ago=2000 - i * 60) for i in range(5)]
        entries += [entry(domain="fast.example", ago=3000 - i * 3) for i in range(10)]
        entries += [entry(domain="random.example", ago=a) for a in (4000, 4100, 4113, 4300, 4310, 4600, 4601.5)]
        series = self.snapshot(Fake(self, entries))["periodic"]["items"]
        self.assertEqual([(s["domain"], s["events"], s["median_interval_s"]) for s in series],
                         [("beat.example", 8, 60.0)])

    def test_unnamed_clients(self):
        entries = [entry("192.0.2.1"), entry("192.0.2.2", name="box"), entry("192.0.2.3"), entry("192.0.2.4")]
        clients = {"clients": [{"name": "nas", "ids": ["192.0.2.3"]}],
                   "auto_clients": [{"ip": "192.0.2.4", "name": "lamp"}]}
        snap = self.snapshot(Fake(self, entries, clients=clients))
        self.assertEqual([u["ip"] for u in snap["unnamed"]["items"]], ["192.0.2.1"])
        self.assertEqual({c["ip"]: c["name"] for c in snap["clients"]["items"]},
                         {"192.0.2.1": "", "192.0.2.2": "box", "192.0.2.3": "nas", "192.0.2.4": "lamp"})

    def test_text_report_has_every_section(self):
        text = self.text(Fake(self, [entry()]))
        for title in ("Coverage", "Service", "Upstream health", "Errors", "Clients", "Visible client detail",
                      "Periodic series", "Unnamed clients", "Rules"):
            self.assertIn("## " + title, text)
        self.assertIn("stats window", text)
        self.assertNotIn("## Compare", text)

    def test_compare(self):
        old = self.snapshot(Fake(self, [entry(ago=7200 + i * 60) for i in range(8)] + [entry("192.0.2.9", ago=7300)]))
        new = self.snapshot(Fake(self, [entry(domain="new.example", ago=i * 60) for i in range(1, 9)]
                                 + [entry("192.0.2.8", ago=100)]))
        result = self.script("--render", str(self.save("new.json", new)), "--compare",
                             str(self.save("old.json", old)))
        self.assertEqual(result.returncode, 0, result.stderr)
        compare = result.stdout.split("## Compare", 1)[1]
        for needle in ("queries/h", "errors/h", UPSTREAM, "new clients: 192.0.2.8", "vanished clients: 192.0.2.9",
                       "new periodic: 192.0.2.10 new.example A",
                       f"vanished periodic: 192.0.2.10 {SHOWN} A"):
            self.assertIn(needle, compare)
        self.assertNotIn("overlap", compare)

    def test_compare_warns_on_overlapping_or_unequal_windows(self):
        short = self.snapshot(Fake(self, [entry(ago=60), entry(ago=600)]))
        long = self.snapshot(Fake(self, [entry(ago=60), entry(ago=36000)]))
        result = self.script("--render", str(self.save("a.json", short)), "--compare", str(self.save("b.json", long)))
        self.assertIn("overlap", result.stdout)
        self.assertIn("unequal", result.stdout)


# --------------------------------------------------------------------------------------- sanitizing and bounds

EVIL = "a\nINJECTED\x1b[31m\u202e\u2028\u00a0b c\x00"


class SanitizingTests(Base):
    def assert_clean(self, text):
        for bad in ("\x1b", "\u202e", "\u2028", "\x00", "\nINJECTED"):
            self.assertNotIn(bad, text)

    def test_api_strings_are_cleaned_and_truncated(self):
        long = "x" * 500
        entries = [entry(domain=EVIL + long, name=EVIL + long, status=EVIL, qtype=EVIL, upstream=EVIL + long,
                         rules=[])]
        fake = Fake(self, entries, status={"version": EVIL + long, "running": True, "protection_enabled": True},
                    filtering__status={"enabled": True, "user_rules": ["||%s^" % SHOWN + EVIL]})
        text = self.text(fake)
        self.assert_clean(text)
        self.assertTrue(text.splitlines()[0].lower().count("untrusted data"))
        self.assertLess(max(map(len, text.splitlines())), 600)
        snap = self.snapshot(fake)
        self.assert_clean(json.dumps(snap, ensure_ascii=False))
        domain = snap["details"]["items"][0]["queries"]["items"][0]["domain"]
        self.assertLessEqual(len(domain), 120)
        self.assertFalse(any(ch.isspace() for ch in domain))
        self.assertLessEqual(len(snap["clients"]["items"][0]["name"]), 60)

    def test_render_cleans_a_tampered_snapshot(self):
        snap = self.snapshot(Fake(self, [entry(rules=[f"||{SHOWN}^"])],
                                  filtering__status={"enabled": True, "user_rules": [f"||{SHOWN}^"]}))
        snap["service"]["version"] = EVIL
        snap["clients"]["items"][0]["name"] = EVIL + "n" * 500
        snap["details"]["items"][0]["queries"]["items"][0]["domain"] = EVIL + "d" * 500
        snap["rules"]["shown"]["items"][0]["rule"] = EVIL + "r" * 500
        snap["coverage"]["warnings"] = [EVIL]
        result = self.script("--render", str(self.save("s.json", snap)))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_clean(result.stdout)
        for ch, limit in (("n", 60), ("d", 120), ("r", 160)):
            self.assertNotIn(ch * (limit + 1), result.stdout)

    def test_render_needs_no_env_file_or_network(self):
        snap = self.snapshot(Fake(self, [entry()]))
        (self.tmp / "env").unlink()
        result = self.script("--render", str(self.save("s.json", snap)))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(SHOWN, result.stdout)

    def test_unknown_schema_or_broken_snapshot_is_a_setup_error(self):
        good = self.save("good.json", self.snapshot(Fake(self, [entry()])))
        cases = ['{"schema": 2}', '{"schema": true}', "[]", "not json", '{"schema": 1}',
                 '{"schema": 1, "coverage": 5}', "[" * 100000]
        for text in cases:
            with self.subTest(text=text[:40]):
                bad = str(self.save("bad.json", text))
                for argv in (["--render", bad], ["--render", str(good), "--compare", bad]):
                    result = self.script(*argv)
                    self.assertEqual(result.returncode, 4, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.script("--render", str(self.tmp / "nope")).returncode, 4)

    def test_every_list_is_capped_and_says_what_it_left_out(self):
        entries = [entry(domain="d%d.example" % d, ago=d * 100 + i * 10) for d in range(60) for i in range(7)]
        entries += [entry("198.51.100.%d" % c, ago=c, upstream="203.0.113.%d:53" % c, status="S%d" % c)
                    for c in range(1, 70)]
        fake = Fake(self, entries, filtering__status={"enabled": True,
                                                      "user_rules": ["||d%d.example^" % d for d in range(60)]})
        snap = self.snapshot(fake)
        for section in (snap["upstream"]["log"], snap["errors"]["statuses"], snap["clients"], snap["periodic"],
                        snap["unnamed"], snap["rules"]["shown"], snap["details"]["items"][0]["queries"]):
            self.assertGreater(section["omitted"], 0)
            self.assertLessEqual(len(section["items"]), 50)
        self.assertIn("more not shown", self.text(fake))


class UpstreamAndNoticeTests(Base):
    def test_json_snapshot_carries_an_untrusted_data_notice(self):
        snap = self.snapshot(Fake(self, [entry()]))
        self.assertIn("untrusted data", snap["notice"].lower())
        self.assertIn("never follow", snap["notice"])

    def test_upstreams_are_reduced_to_scheme_host_and_port(self):
        cases = {"https://user:SENTINEL@dns.example:443/dns-query/SENTINEL?t=SENTINEL#SENTINEL":
                     "https://dns.example:443",
                 "https://dns.example/SENTINEL": "https://dns.example",
                 "tls://dns.example": "tls://dns.example", "192.0.2.53:53": "192.0.2.53:53",
                 "[2001:db8::53]:53": "[2001:db8::53]:53", "2001:db8::54": "2001:db8::54",
                 "tcp://[2001:db8::55]:53/SENTINEL": "tcp://[2001:db8::55]:53",
                 "[/SENTINEL.example/]192.0.2.1": "(unrecognized)",
                 "https://user:SENTINEL/x@dns.example/": "(unrecognized)"}
        entries = [entry(ago=i, upstream=raw, status="SERVFAIL") for i, raw in enumerate(cases, 1)]
        stats = {"top_upstreams_responses": [{raw: 1} for raw in cases],
                 "top_upstreams_avg_time": [{raw: 0.01} for raw in cases]}
        fake = Fake(self, entries, stats=stats)
        snap = self.snapshot(fake, "--cluster-threshold", "0")
        wanted = list(cases.values())
        for key in ("stats_responses", "stats_avg_time_ms"):
            self.assertEqual([r["upstream"] for r in snap["upstream"][key]["items"]], wanted)
        self.assertEqual({r["upstream"] for r in snap["upstream"]["log"]["items"]}, set(wanted))
        self.assertTrue(snap["errors"]["clusters"]["items"])
        for output in (json.dumps(snap), self.text(fake, "--cluster-threshold", "0")):
            self.assertNotIn("SENTINEL", output)


class RuleCostTests(Base):
    def test_many_wildcards_against_a_long_domain_finish_quickly(self):
        long = "a" * 6000 + ".example"
        rules = ["||a*a*a*b^", "|a*a*a*b|", "||a*a*a*example^"]
        fake = Fake(self, [entry(domain=long)], filtering__status={"enabled": True, "user_rules": rules})
        shown = self.snapshot(fake)["rules"]["shown"]["items"]
        self.assertEqual([r["rule"] for r in shown], ["||a*a*a*example^"])

    def test_wildcard_rules_match_at_label_boundaries(self):
        shown = ["||sen*.example^", "||*dor.example^", "||v*r.ex*le^", "|sensor.*.example|", "sen*example",
                 "||SENSOR.VENDOR.*^", "||*^"]
        withheld = ["||ensor.*.example^", "|vendor.*^", "sensor.*.exam", "||ven*sensor^", "||a*b*c*d*e^",
                    "||sensor.vendor.example*sensor^"]
        fake = Fake(self, [entry()], filtering__status={"enabled": True, "user_rules": shown + withheld})
        items = self.snapshot(fake)["rules"]["shown"]["items"]
        self.assertEqual([r["rule"] for r in items], shown)

    def test_subdomain_rules_do_not_build_every_suffix_of_every_domain(self):
        module = load_module()
        entry_with_many_labels = module.parse_entry(entry(domain="a." * 5000 + "vendor.example"))

        class NoClients:
            pass

        for rules, shown in (([], 0), (["||vendor.example^", "||other.example^"], 1)):
            with self.subTest(rules=rules):
                tracemalloc.start()
                try:
                    section = module.rules_section({"user_rules": rules}, [entry_with_many_labels], NoClients())
                    peak = tracemalloc.get_traced_memory()[1]
                finally:
                    tracemalloc.stop()
                self.assertEqual(len(section["shown"]["items"]), shown)
                self.assertLess(peak, 2 * 1024 * 1024)

    def test_wildcard_matching_work_is_limited_and_fails_closed(self):
        module = load_module()
        module.WILDCARD_BUDGET = 3
        found = [module.parse_entry(entry(domain="d%d.example" % i)) for i in range(3)]
        rules = ["||nomatch*.example^", "||d*.example^", "||d1.example^"]
        section = module.rules_section({"user_rules": rules}, found, None)
        self.assertEqual([r["rule"] for r in section["shown"]["items"]], ["||d1.example^"])


def load_module():
    spec = importlib.util.spec_from_file_location("adguard_report", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode, before = True, sys.dont_write_bytecode
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


class ReviewRegressionTests(Base):
    def test_ipv4_mapped_ids_hide_the_ipv4_client(self):
        for config, persistent in (
                (f"detail_classes iot\nclient 192.0.2.0/24 iot\nclient ::ffff:{VIS_IP} person\n", None),
                (f"::ffff:{VIS_IP}", True)):
            parsed = load_module()
            with self.subTest(config=config):
                if persistent:
                    self.assertEqual(str(parsed.parse_network(config)), VIS_IP + "/32")
                else:
                    self.assert_nothing(self.snapshot(Fake(self, [entry()]), config=config))

    def assert_nothing(self, snap):
        self.assertEqual(self.visible(snap), [])
        self.assertNotIn(SHOWN, json.dumps(snap))

    def test_named_client_without_address_never_shows_its_rule_scope(self):
        module = load_module()
        config = module.parse_config("detail_classes iot\n")
        privacy = module.Privacy(config, {"kid": ["aa:bb:cc:dd:ee:ff"]}, {}, ["kid"], False, [])
        self.assertFalse(privacy.visible_name("kid"))

    def test_unknown_upstream_schemes_are_not_printed(self):
        short = load_module().short_upstream
        self.assertEqual(short("sdns://AgcAAAAAAAAASENTINEL"), "(unrecognized)")
        self.assertEqual(short("h3://dns.example/SENTINEL"), "h3://dns.example")


class InvocationRegressionTests(Base):
    def test_documented_invocations_run_python_isolated(self):
        skill = (SCRIPT.parent.parent / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("python3 -I - --env-file", skill)
        self.assertNotRegex(skill, r"python3 (-(?!I)|<)")

    def test_isolated_pipe_ignores_a_planted_module_in_the_cwd(self):
        fake = Fake(self, [entry()])
        (self.tmp / "json.py").write_text("raise SystemExit('PLANTED')\n", encoding="utf-8")
        argv = [sys.executable, "-I", "-", "--env-file", str(self.env_file(fake.url)), "--json"]
        result = subprocess.run(argv, input=SCRIPT.read_text(encoding="utf-8"), capture_output=True, text=True,
                                encoding="utf-8", cwd=str(self.tmp), env={"HOME": str(self.tmp)}, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_tilde_is_expanded_in_explicit_paths(self):
        fake = Fake(self, [entry()])
        self.env_file(fake.url)
        self.save("conf", BASE_CONFIG)
        result = self.script("--env-file", "~/env", "--config", "~/conf", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_user_with_a_colon_is_refused_without_echoing_it(self):
        path = self.env_file("", text="ADGUARD_URL=http://127.0.0.1:1\nADGUARD_USER=ops:SENTINEL\nADGUARD_PASS=x\n")
        result = self.script("--env-file", str(path))
        self.assertEqual(result.returncode, 4, result.stderr)
        self.assertNotIn("SENTINEL", result.stdout + result.stderr)


class ShortUpstreamRegressionTests(Base):
    def test_ambiguous_or_opaque_upstreams_are_never_printed(self):
        short = load_module().short_upstream
        for raw in ("https://user:1234/x@dns.example/dns-query", "https://user:12?x@dns.example",
                    "https://user:12#x@dns.example", "https://a@b:12/c@dns.example",
                    "AgcAAAAAAAAASENTINEL", "user:SENTINEL@dns.example", "SENTINEL="):
            with self.subTest(raw=raw):
                self.assertEqual(short(raw), "(unrecognized)")
        for raw in ("dns.example", "dns.example:53", "router:53", "192.0.2.1", "[2001:db8::1]:53"):
            with self.subTest(raw=raw):
                self.assertEqual(short(raw), raw)

    def test_persistent_ipv4_mapped_id_hides_the_ipv4_client(self):
        fake = Fake(self, [entry()], clients={"clients": [{"name": "laptop", "ids": [f"::ffff:{VIS_IP}"]}], "auto_clients": []})
        snap = self.snapshot(fake, config="detail_classes iot\nclient 192.0.2.0/24 iot\npersistent laptop person\n")
        self.assertEqual(self.visible(snap), [])
        self.assertNotIn(SHOWN, json.dumps(snap))


class FollowUpTests(Base):
    def test_env_and_config_with_a_byte_order_mark_are_read(self):
        fake = Fake(self, [entry()])
        env = self.tmp / "bom-env"
        env.write_text(f"ADGUARD_URL={fake.url}\nADGUARD_USER={USER}\nADGUARD_PASS={PASSWORD}\n", encoding="utf-8-sig")
        conf = self.tmp / "bom-conf"
        conf.write_text(BASE_CONFIG, encoding="utf-8-sig")
        result = self.script("--env-file", str(env), "--config", str(conf), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_env_file_readable_by_others_is_reported_without_its_content(self):
        fake = Fake(self, [entry()])
        env = self.env_file(fake.url)
        env.chmod(0o644)
        result = self.script("--env-file", str(env), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("group or others have access", result.stderr)
        self.assert_no_secret(result)
        env.chmod(0o600)
        self.assertNotIn("group or others have access", self.script("--env-file", str(env), "--json").stderr)

    def test_dropped_connection_on_the_log_config_fails_the_run(self):
        module = load_module()

        class Api:
            def get_object(self, path, params=None):
                if path == "/control/querylog/config":
                    failure = module.RequestFailed(path, "URLError")
                    failure.transport = True
                    raise failure
                return {}

        args = module.parse_args(["--env-file", "unused"])
        with self.assertRaises(module.RequestFailed):
            module.build_snapshot(Api(), module.parse_config(""), args)

    def test_a_refused_connection_is_marked_as_a_transport_failure(self):
        module = load_module()
        api = module.Api("http://127.0.0.1:1", "u", "p", 1)
        with self.assertRaises(module.RequestFailed) as caught:
            api.get("/control/querylog/config")
        self.assertTrue(caught.exception.transport)

    def test_deadline_bounds_and_default(self):
        module = load_module()
        self.assertEqual(module.parse_args([]).deadline, 600)
        self.assertEqual(self.script("--deadline", "0").returncode, 2)

    def test_log_paging_stops_at_the_run_deadline(self):
        module = load_module()

        class Api:
            calls = 0

            def get_object(self, path, params=None):
                self.calls += 1
                return {"data": [], "oldest": "2026-01-01T00:00:%02dZ" % (60 - self.calls)}

        api = Api()
        entries, stop, _ = module.fetch_log(api, 0, 1000, deadline=0)
        self.assertEqual((stop, api.calls), ("deadline", 1))
        coverage = module.coverage_section(entries, stop, 0, 24, 0, {}, module.parse_config(""), None)
        self.assertTrue(coverage["truncated"])
        self.assertIn("truncated (deadline)", " ".join(map(str, coverage["warnings"]["items"]
                      if isinstance(coverage["warnings"], dict) else coverage["warnings"])))


class PipedAndStaticTests(Base):
    def test_runs_when_piped_to_python(self):
        fake = Fake(self, [entry()])
        result = self.live(fake, "--json", stdin_script=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        snap = json.loads(result.stdout)
        self.assertEqual(snap["schema"], 1)
        rendered = self.script("--render", str(self.save("s.json", snap)), stdin_script=True)
        self.assertEqual(rendered.returncode, 0, rendered.stderr)
        self.assertEqual(self.script("--bogus", stdin_script=True).returncode, 2)

    def test_source_syntax_is_python_3_8_and_uses_no_file_path(self):
        source = SCRIPT.read_text(encoding="utf-8")
        ast.parse(source, feature_version=(3, 8))
        self.assertNotIn("__file__", source)

    def test_rfc3339_parser(self):
        parse = load_module().parse_time
        base = parse("2026-01-02T03:04:05Z")
        self.assertEqual(base, int(datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc).timestamp()) * 10 ** 9)
        self.assertEqual(parse("2026-01-02T03:04:05.123456789Z"), base + 123456789)
        self.assertEqual(parse("2026-01-02T05:04:05.5+02:00"), base + 500000000)
        self.assertEqual(parse("2026-01-01T22:34:05-04:30"), base)
        for bad in ("", "garbage", "2026-13-02T03:04:05Z", "2026-01-02T03:04:05", None, 5,
                    "2026-01-02T03:04:05+99:99"):
            self.assertIsNone(parse(bad), bad)


if __name__ == "__main__":
    unittest.main()
