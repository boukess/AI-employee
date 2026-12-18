// Quote request on /hire.html. Builds a plain text email and opens the visitor's own mail app.
// Nothing is sent from this site: the visitor reviews and presses send themselves.
(function () {
  var TO = "boukeorg@gmail.com";
  var form = document.getElementById("quote-form");
  var status = document.getElementById("quote-status");
  var copyBtn = document.getElementById("quote-copy");
  if (!form) return;

  function val(name) {
    var el = form.elements.namedItem(name);
    return el && "value" in el ? String(el.value || "").trim() : "";
  }

  function services() {
    var picked = [];
    form.querySelectorAll('input[name="service"]:checked').forEach(function (b) { picked.push(b.value); });
    return picked.length ? picked.join(", ") : "Not sure yet";
  }

  function body() {
    return [
      "Hi BOUKE,",
      "",
      "I would like to book a consultation.",
      "",
      "Business: " + val("business"),
      "Website: " + (val("website") || "None yet"),
      "Services: " + services(),
      "Biggest time or customer leak: " + (val("problem") || "We can talk about it on the call"),
      "Budget: " + (val("budget") || "Not sure"),
      "Timeline: " + (val("timeline") || "Flexible"),
      "",
      "Thanks,",
      val("name")
    ].join("\n");
  }

  function check() {
    var missing = ["business", "name"].filter(function (n) { return !val(n); });
    if (missing.length) {
      status.textContent = "Please add your business name and your name first.";
      form.elements.namedItem(missing[0]).focus();
      return false;
    }
    return true;
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!check()) return;
    var subject = "Consultation request: " + val("business");
    location.href = "mailto:" + TO + "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body());
    status.textContent = "Your email app should open with the request filled in. Press send there. If nothing opened, use Copy instead and email " + TO + ".";
  });

  if (copyBtn) copyBtn.addEventListener("click", function () {
    if (!check()) return;
    navigator.clipboard.writeText("To: " + TO + "\n\n" + body()).then(function () {
      status.textContent = "Copied. Paste it into an email to " + TO + ". Nothing was sent.";
    }, function () {
      status.textContent = "Clipboard blocked in this browser. Email " + TO + " directly.";
    });
  });
})();
