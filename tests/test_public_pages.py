"""The public pages: home and privacy. No sign-in."""


def test_privacy_page_is_public(app):
    page = app.test_client().get('/privacy')
    assert page.status_code == 200
    text = page.get_data(as_text=True)
    for part in ('What we keep', 'notify.lk', 'Google Drive', 'stop text messages'):
        assert part in text, part


def test_home_page_links_to_privacy(app):
    assert 'href="/privacy"' in app.test_client().get("/").get_data(as_text=True)


def test_staff_sign_in_is_only_in_the_footer(app):
    html = app.test_client().get('/').get_data(as_text=True)
    nav = html[html.index('<nav class="nav"'):html.index('</nav>')]
    footer = html[html.index('<footer'):html.index('</footer>')]
    assert '/app/login' not in nav
    assert 'Staff sign in' in footer
