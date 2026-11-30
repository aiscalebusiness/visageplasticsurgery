document.addEventListener("submit", function (event) {
  const form = event.target.closest("form[data-static-form]");
  if (!form) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  let notice = form.querySelector("[data-submission-notice]");
  if (!notice) {
    notice = document.createElement("p");
    notice.dataset.submissionNotice = "";
    notice.setAttribute("role", "alert");
    form.appendChild(notice);
  }
  notice.textContent =
    "This preview does not send or save submissions. Please contact the clinic directly using the contact details on this page.";
}, true);
