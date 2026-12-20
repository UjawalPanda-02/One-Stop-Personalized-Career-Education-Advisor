import uuid, os

email = uuid.uuid4().hex + "@example.org"
password = uuid.uuid4().hex
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"))
    p = b.new_page()
    p.set_default_timeout(3500)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(os.getenv("TEST_URL", "http://127.0.0.1:8010/"))
    p.wait_for_selector("#comparison select", state="attached")
    if os.getenv("SCREENSHOT"):
        p.screenshot(path="home.png")
    p.click("#registerBtn")
    for k, v in [
        ("fullName", "Test Student"),
        ("email", email),
        ("password", password),
    ]:
        p.fill("#" + k, v)
    for k in ["currentClass", "stream", "state"]:
        p.select_option("#" + k, index=1)
    p.click("#registrationModal button[type=submit]")
    p.wait_for_selector("#student:visible")
    p.click('a[href="#aptitude"]')
    p.click("#startTestBtn")
    n = p.evaluate("appData.aptitudeQuestions.length")
    for i in range(n):
        p.locator(".answer-option").nth(0 if i + 1 in (1, 6, 8, 11, 21) else 3).click()
        p.click("#nextBtn")
    p.wait_for_selector(".career-result")
    print(n, p.locator(".career-result h4").all_text_contents(), errors)
    assert not errors
    assert n == 25 and p.locator(".career-result").count() == 5
    assert (
        p.locator(".career-result h4").first.inner_text() == "Engineering & Technology"
    )
    assert p.locator(".career-result progress").first.get_attribute("value") == "100"
    assert p.locator(".career-result progress").last.get_attribute("value") != "100"
    with p.expect_download() as download:
        p.click("#report")
    assert "Engineering" in download.value.path().read_text()
    p.click('a[href="#colleges"]')
    assert p.locator("#colleges a[href^='https://']").count() == 4
    assert not p.locator("#colleges details").evaluate("d => d.open")
    p.click("#colleges summary")
    p.fill("#budget", "10000")
    assert p.locator(".college-card:visible").count() == 1
    p.locator(".college-card:visible button").click()
    p.click('a[href="#dashboard"]')
    p.fill("#eventName", "Entrance exam")
    p.fill("#eventDate", "2030-01-01")
    p.click("#deadlineForm button")
    p.click("#logout")
    p.wait_for_selector("#registerBtn:visible")
    p.click("#loginBtn")
    p.fill("#loginEmail", email)
    p.fill("#loginPassword", password)
    p.click("#loginForm button")
    p.wait_for_selector("#student:visible")
    assert "Entrance exam" in p.inner_text("#upcomingDeadlines")
    assert "College" in p.inner_text("#savedColleges") or "University" in p.inner_text(
        "#savedColleges"
    )
    p.click('a[href="#aptitude"]')
    assert p.locator(".career-result:visible").count() == 5
    p.click("#retake")
    p.click("#language")
    assert "संख्याओं" in p.inner_text("#questionText")
    p.click('a[href="#careers"]')
    p.locator("#comparison input").first.check()
    assert (
        "Technical expertise"
        in p.locator("#comparison article").first.locator("p").last.inner_text()
    )
    if os.getenv("CHECK_OFFLINE"):
        p.fill("#question", "What should I study?")
        p.click("#coach button")
        p.wait_for_selector("#reply:text('Gemini is offline')")
    p.click('a[href="#scholarships"]')
    assert p.locator("#scholarships a[href^='https://']").count() == 4
    assert not p.locator("#scholarships details").evaluate("d => d.open")
    p.click("#scholarships summary")
    p.fill("#income", "200000")
    p.fill("#percent", "70")
    p.check("#wb")
    assert "Possible match" in p.locator(".eligibility").nth(1).inner_text()
    p.set_viewport_size({"width": 390, "height": 844})
    for page in [
        "home",
        "dashboard",
        "careers",
        "colleges",
        "scholarships",
        "timeline",
        "aptitude",
    ]:
        p.click(f'a[href="#{page}"]')
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), page
    assert not errors, errors
