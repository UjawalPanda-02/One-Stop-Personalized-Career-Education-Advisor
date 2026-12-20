const el = (id) => document.getElementById(id);
let hindi = false;
const translations = [
  "मुझे संख्याओं और गणनाओं के साथ काम करना पसंद है",
  "मुझे साहित्य पढ़ना और विश्लेषण करना पसंद है",
  "मुझे प्रयोग और शोध करना पसंद है",
  "मैं अकेले की तुलना में टीम में काम करना पसंद करता हूँ",
  "मेरे लिए अधिक वेतन से ज़्यादा नौकरी की सुरक्षा महत्वपूर्ण है",
  "मुझे जटिल तार्किक समस्याएँ हल करना पसंद है",
  "मुझे समाज और अर्थव्यवस्था को समझने में रुचि है",
  "मुझे सिद्धांत से अधिक व्यावहारिक काम पसंद है",
  "मैं लोगों के सामने सहजता से बोल सकता हूँ",
  "मुझे रचनात्मक अभिव्यक्ति वाले काम पसंद हैं",
  "मुझे तकनीक और कंप्यूटर में रुचि है",
  "मैं सरकारी सेवा में काम करना चाहता हूँ",
  "मुझे पैसे और बजट का प्रबंधन पसंद है",
  "मैं बारीकियों पर ध्यान देकर व्यवस्थित काम करता हूँ",
  "मुझे तय समय से अधिक लचीले घंटे पसंद हैं",
  "मुझे मानव व्यवहार और मनोविज्ञान में रुचि है",
  "मुझे लिखना और विचार साझा करना पसंद है",
  "मुझे व्यवसाय और उद्यमिता में रुचि है",
  "मुझे स्पष्ट नियमों और प्रक्रियाओं वाली नौकरियाँ पसंद हैं",
  "मेरे लिए समाज पर सकारात्मक प्रभाव डालना महत्वपूर्ण है",
  "मैं सोच-समझकर जोखिम लेने में सहज हूँ",
  "मुझे दूसरों को पढ़ाना और समझाना पसंद है",
  "मुझे बाहर की तुलना में कार्यालय में काम करना पसंद है",
  "मुझे इतिहास और संस्कृति में रुचि है",
  "मुझे तेज़ तरक्की से अधिक स्थिर प्रगति पसंद है",
];

async function api(path, data) {
  const response = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Advisor": "1" },
          body: JSON.stringify(data),
        }
      : {},
  );
  const result = await response.json();
  if (!response.ok)
    throw Error(
      typeof result.detail === "string"
        ? result.detail
        : "Check your form entries",
    );
  return result;
}

async function authenticate(event, register) {
  event.preventDefault();
  const fields = register
    ? ["fullName", "email", "password", "currentClass", "state", "stream"]
    : [];
  const data = register
    ? Object.fromEntries(fields.map((id) => [id, el(id).value]))
    : { email: el("loginEmail").value, password: el("loginPassword").value };
  try {
    await api(register ? "register" : "login", data);
    location.reload();
  } catch (error) {
    alert(error.message);
  }
}
const handleRegistration = (event) => authenticate(event, true);
const handleLogin = (event) => authenticate(event, false);

let saving = Promise.resolve();
function persist() {
  const { answers, colleges, deadlines } = currentUser;
  saving = saving
    .then(() => api("plan", { answers, colleges, deadlines }))
    .catch((error) => alert("Changes not saved. " + error.message));
  return saving;
}

function calculateResults() {
  const traits = {};
  for (const q of appData.aptitudeQuestions) {
    (traits[q.category] ??= []).push(4 - aptitudeAnswers[q.id]);
  }
  const average = (key) =>
    traits[key].reduce((a, b) => a + b, 0) / traits[key].length;
  testResults = appData.careerPaths
    .map((career) => {
      const keys = Object.keys(career.compatibility).filter(
        (key) => traits[key],
      );
      const total = keys.reduce((n, k) => n + career.compatibility[k], 0);
      const score = keys.reduce(
        (n, k) => n + average(k) * career.compatibility[k],
        0,
      );
      keys.sort((a, b) => average(b) - average(a));
      const reason =
        "Interest ratings · " +
        keys
          .map((k) => k.replaceAll("_", " ") + " " + average(k) + "/4")
          .join(" · ");
      return { ...career, reason, matchScore: (5 * score) / (4 * total) };
    })
    .sort((a, b) => b.matchScore - a.matchScore)
    .slice(0, 5);
}

function updateSavedColleges() {
  el("savedColleges").textContent =
    appData.colleges
      .filter((c) => currentUser.colleges.includes(c.id))
      .map((c) => c.name)
      .join(" · ") || "Save colleges from the directory.";
}

function updateUpcomingDeadlines() {
  const list = el("upcomingDeadlines");
  list.textContent = currentUser.deadlines.length ? "" : "No deadlines added.";
  currentUser.deadlines
    .sort((a, b) => a[1].localeCompare(b[1]))
    .forEach(([name, date], i) => {
      const row = document.createElement("p");
      row.textContent = date + " · " + name + " ";
      const remove = document.createElement("button");
      remove.textContent = "Remove";
      remove.onclick = () => {
        currentUser.deadlines.splice(i, 1);
        persist();
        updateUpcomingDeadlines();
      };
      row.append(remove);
      list.append(row);
    });
}

function comparison(index) {
  const panel = document.createElement("article");
  panel.className = "dashboard-card";
  const select = document.createElement("select");
  select.className = "form-control";
  select.setAttribute("aria-label", "Career " + (index + 1));
  const details = document.createElement("div");
  const paths = appData.careerPaths;
  paths.forEach((c) => select.add(new Option(c.title, c.id)));
  select.value = testResults?.[index].id || paths[index].id;
  select.onchange = () => {
    const c = paths[select.selectedIndex];
    details.innerHTML = `<p>${c.description}</p><strong>${c.salaryRange.entry} → ${c.salaryRange.senior}</strong>
            <p>${c.degrees.join(" / ")} · ${c.entranceExams.join(", ")}</p>
            <h4>Which skills do you already have?</h4>
            ${c.skills.map((s) => `<label><input type="checkbox"> ${s}</label>`).join(" ")}
            <p aria-live="polite"></p>`;
    details.onchange = () => {
      const gaps = c.skills.filter(
        (s, i) => !details.querySelectorAll("input")[i].checked,
      );
      details.lastElementChild.textContent = gaps.length
        ? "Week 1 · Study " +
          gaps[0] +
          ". Week 2 · Try a small " +
          c.jobRoles[0] +
          " project using " +
          (gaps[1] || gaps[0]) +
          ". Week 3 · Ask a mentor for feedback."
        : "Build a portfolio for a " +
          c.jobRoles[0] +
          " role and request feedback.";
    };
    details.onchange();
  };
  select.onchange();
  panel.append(select, details);
  el("comparison").append(panel);
}

async function setupPlanner() {
  try {
    currentUser = await api("me");
  } catch {
    el("student").textContent = "Account service unavailable";
  }
  if (currentUser) {
    updateUIForLoggedInUser();
    el("student").textContent = [
      currentUser.fullName,
      currentUser.currentClass,
      currentUser.stream,
      currentUser.state,
    ]
      .filter(Boolean)
      .join(" · ");
    el("logout").classList.remove("hidden");
    el("logout").onclick = async () => {
      await saving;
      await api("logout", {});
      location.reload();
    };
    if (Object.keys(currentUser.answers).length) {
      aptitudeAnswers = currentUser.answers;
      calculateResults();
      displayResults();
      el("testStart").classList.add("hidden");
      el("testResults").classList.remove("hidden");
      el("questionProgress").textContent = "Completed";
      el("testProgress").style.width = "100%";
    }
    showSection("dashboard");
    updateActiveNav("dashboard");
  }
  comparison(0);
  comparison(1);
  el("coach").onsubmit = async (event) => {
    event.preventDefault();
    const reply = el("reply");
    reply.textContent = "Thinking…";
    try {
      const career =
        document.querySelector("#comparison select").selectedOptions[0].text;
      reply.textContent = (
        await api("ask", { career, question: el("question").value })
      ).reply;
    } catch (error) {
      reply.textContent = error.message;
    }
  };
  el("language").onclick = () => {
    hindi = !hindi;
    el("language").textContent = hindi ? "English" : "हिन्दी";
    document.querySelectorAll(".nav__link").forEach((a, i) => {
      a.dataset.original ||= a.textContent;
      a.textContent = hindi
        ? [
            "होम",
            "डैशबोर्ड",
            "रुचि परीक्षण",
            "करियर",
            "कॉलेज",
            "समयरेखा",
            "छात्रवृत्ति",
          ][i]
        : a.dataset.original;
    });
    el("startTestBtn").textContent = hindi
      ? "परीक्षण शुरू करें"
      : "Start Assessment";
    if (!el("testQuestions").classList.contains("hidden")) displayQuestion();
  };
  el("retake").onclick = () => {
    el("testResults").classList.add("hidden");
    startAptitudeTest();
  };
  el("report").onclick = () => {
    const a = document.createElement("a");
    a.download = "CareerCompass.txt";
    a.href = URL.createObjectURL(
      new Blob(
        ["CareerCompass · Interest report\n" + el("resultsContent").innerText],
        { type: "text/plain" },
      ),
    );
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  el("deadlineForm").onsubmit = (event) => {
    event.preventDefault();
    if (currentUser.deadlines.length >= 40)
      return alert("Remove a deadline first");
    currentUser.deadlines.push([el("eventName").value, el("eventDate").value]);
    persist();
    updateUpcomingDeadlines();
    event.target.reset();
  };
  el("marks").oninput = el("budget").oninput = filterColleges;
  document.querySelectorAll(".college-card").forEach((card, i) => {
    const id = appData.colleges[i].id;
    const button = document.createElement("button");
    button.className = "btn btn--primary";
    const refresh = () =>
      (button.textContent = currentUser?.colleges.includes(id)
        ? "Remove from shortlist"
        : "Save college");
    button.onclick = () => {
      if (!currentUser) return showModal("loginModal");
      const ids = currentUser.colleges;
      currentUser.colleges = ids.includes(id)
        ? ids.filter((n) => n !== id)
        : ids.concat(id);
      refresh();
      persist();
    };
    refresh();
    card.append(button);
  });
  el("screen").oninput = () => {
    const income = el("income").valueAsNumber,
      marks = el("percent").valueAsNumber;
    const checks = [
      income < 1500000,
      income < 250000 && marks >= 60 && el("wb").checked,
      marks >= 60 && el("child").checked,
    ];
    document.querySelectorAll(".eligibility").forEach((node, i) => {
      node.textContent =
        i === 3
          ? "Check scheme-specific rules"
          : checks[i] && income >= 0 && marks >= 0 && marks <= 100
            ? "Possible match · verify all criteria"
            : "Criteria unmet or incomplete";
    });
  };
}
