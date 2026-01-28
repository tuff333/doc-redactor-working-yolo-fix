// Simple settings save via JSON API.

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("settingsForm");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const data = {
      app_name: form.app_name.value,
      default_ocr_language: form.default_ocr_language.value,
      default_redaction_color: form.default_redaction_color.value,
      keep_temp_files: form.keep_temp_files.checked,
      allow_uploads: form.allow_uploads.checked,
      allow_redacted_output: form.allow_redacted_output.checked
    };

    const res = await fetch("/settings/api", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    });

    const json = await res.json();
    if (json.success) {
      alert("Settings saved.");
    } else {
      alert("Failed to save settings.");
    }
  });
});
