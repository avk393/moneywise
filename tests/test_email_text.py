import json

import pytest

from moneywise.email_text import show_email

# The layout of a Citi alert, with made-up details
HTML = """<!doctype html><html><head><title>Alert</title><style>td {color: red}</style></head>
<body><!-- Date: 01/02/2026 -->
<table><tr><td><span>Amount: $12.34</span></td></tr>
<tr><td><span>Merchant</span></td><td><span>CORNER &amp;
 SHOP</span> Austin US</td></tr>
<tr><td>Time</td><td>01:29 AM&nbsp;ET</td></tr></table>
<img alt="Logo"><script>var x = "<td>no</td>";</script></body></html>"""


@pytest.fixture
def save(tmp_path):
    def run(message):
        path = tmp_path / "message.txt"
        path.write_text(json.dumps(message))
        return str(path)

    return run


def test_shows_visible_text(save):
    assert show_email(save({"subject": "A transaction", "htmlBody": HTML})) == (
        "Subject: A transaction\n"
        "Amount: $12.34\n"
        "Merchant\n"
        "CORNER & SHOP Austin US\n"
        "Time\n"
        "01:29 AM ET"
    )


@pytest.mark.parametrize("message", [{"plaintextBody": "Hi"}, {}, []])
def test_needs_the_html_version(save, message):
    with pytest.raises(ValueError, match="FULL_CONTENT"):
        show_email(save(message))
