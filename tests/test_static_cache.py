def test_static_and_index_disable_stale_browser_cache(client):
    index = client.get("/")
    css = client.get("/static/styles.css")

    assert index.status_code == 200
    assert css.status_code == 200
    assert index.headers.get("cache-control") == "no-cache"
    assert css.headers.get("cache-control") == "no-cache"
