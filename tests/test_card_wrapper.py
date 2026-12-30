from takto_anki.core.card_wrapper import CardWrapper, make_inert_html


def test_make_inert_strips_duplicate_attrs_and_scripts():
    raw = '<div id="typeans" onclick="boom()"><script>alert(1)</script><input name="x" autofocus value="ok"></div>'
    out = make_inert_html(raw)
    assert "id=" not in out
    assert "onclick=" not in out
    assert "name=" not in out
    assert "autofocus" not in out
    assert "<script" not in out
    assert 'value="ok"' in out


def test_flip3d_no_duplicate_ids():
    w = CardWrapper()
    q_html = '<div id="prompt">Domanda</div>'
    a_html = '<div id="prompt">Domanda</div><hr id="answer"><div id="ans">Risposta</div>'
    w.wrap(q_html, 10, "reviewQuestion", "flip3d")
    wrapped = w.wrap(a_html, 10, "reviewAnswer", "flip3d", prompt_back=True)
    assert wrapped.count('id="prompt"') == 0
    assert wrapped.count('id="ans"') == 1


def test_prose_mentioning_wrapper_is_not_skipped():
    w = CardWrapper()
    html = "<p>Note about takto-wrap styling class in prose.</p>"
    wrapped = w.wrap(html, 7, "reviewQuestion", "stacked")
    assert 'class="takto-wrap tkt-stacked"' in wrapped


def test_already_wrapped_template_is_skipped():
    w = CardWrapper()
    html = '<div class="stack-wrap">Custom</div>'
    assert w.wrap(html, 3, "reviewQuestion", "stacked") == html


def test_lru_cache_is_bounded():
    w = CardWrapper(max_entries=3)
    for cid in range(5):
        w.wrap(f"Q{cid}", cid, "reviewQuestion", "stacked")
    assert len(w._cache) == 3
    assert 0 not in w._cache
    assert 4 in w._cache
