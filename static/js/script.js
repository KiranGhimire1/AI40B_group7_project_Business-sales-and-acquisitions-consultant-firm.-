// ----- Forgot password page -----
(function () {
  const form = document.getElementById("request-form");
  if (!form) return; // not the forgot password page

  // Change these to match your Flask routes
  const REQUEST_ENDPOINT = "/forgot-password"; // POST { email, method }
  const OTP_PAGE = "/verify-otp";              // page where the user enters the 6-digit code

  const emailInput = document.getElementById("email");
  const emailError = document.getElementById("email-error");
  const formError = document.getElementById("form-error");
  const continueBtn = document.getElementById("continue");
  const formState = document.getElementById("form-state");
  const sentState = document.getElementById("sent-state");

  const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function validateEmail() {
    const value = emailInput.value.trim();
    emailError.textContent = "";
    emailInput.removeAttribute("aria-invalid");

    if (!value) {
      emailError.textContent = "Enter your email address.";
    } else if (!EMAIL_PATTERN.test(value)) {
      emailError.textContent = "Enter a valid email address, like name@example.com.";
    } else {
      return true;
    }
    emailInput.setAttribute("aria-invalid", "true");
    emailInput.focus();
    return false;
  }

  emailInput.addEventListener("input", function () {
    if (emailInput.getAttribute("aria-invalid")) {
      emailError.textContent = "";
      emailInput.removeAttribute("aria-invalid");
    }
  });

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    formError.hidden = true;
    if (!validateEmail()) return;

    const email = emailInput.value.trim();
    const method = form.elements.method.value;

    continueBtn.disabled = true;
    continueBtn.textContent = "Sending…";

    try {
      const res = await fetch(REQUEST_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email, method: method })
      });

      if (!res.ok) throw new Error("Request failed with status " + res.status);

      if (method === "otp") {
        window.location.href = OTP_PAGE + "?email=" + encodeURIComponent(email);
        return;
      }

      document.getElementById("sent-title").textContent = "Check your email";
      document.getElementById("sent-text").textContent =
        "If an account exists for " + email + ", we’ve sent a link to reset your password.";
      formState.hidden = true;
      sentState.hidden = false;
    } catch (err) {
      formError.textContent = "We couldn’t send the reset request. Check your connection and try again.";
      formError.hidden = false;
    } finally {
      continueBtn.disabled = false;
      continueBtn.textContent = "Continue";
    }
  });
})();