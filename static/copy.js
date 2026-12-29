const button = document.getElementById("copy");
if (navigator.clipboard) {
  button.hidden = false;
  button.addEventListener("click", async () => {
    const status = document.getElementById("copied");
    try {
      await navigator.clipboard.writeText(document.getElementById("update-text").textContent);
      status.textContent = "Text copied.";
    } catch {
      status.textContent = "Copying was blocked. Select the text above instead.";
    }
  });
}
