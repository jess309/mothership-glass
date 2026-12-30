# SPDX-License-Identifier: GPL-3.0-only
"""Run with the built mothership-browser. This fixture uses no network."""
import json
import subprocess
import sys

browser = subprocess.Popen([sys.argv[1], "--self-test"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)


def call(action=None, target="", text=""):
    if action:
        print(json.dumps(dict(action=action, target=target, text=text)), file=browser.stdin, flush=True)
    return json.loads(browser.stdout.readline())


try:
    assert call()["ok"]
    view = json.loads(call("web_read")["result"])
    field, button = view["controls"]  # the password input is excluded
    assert call("web_type", field, "Draft 42")["ok"]
    assert not call("web_click", button)["ok"]  # stale
    view = json.loads(call("web_read")["result"])
    assert call("web_click", view["controls"][1])["ok"]
    assert json.loads(call("web_read")["result"])["title"] == "Draft 42"
    assert not call("web_open", "file:///")["ok"]
finally:
    browser.stdin.close()
    browser.wait(6)
