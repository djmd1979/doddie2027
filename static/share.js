const picture = document.getElementById("picture");
const caption = document.getElementById("caption").textContent;
const shareButton = document.getElementById("share");
const copyButton = document.getElementById("copy");
const result = document.getElementById("status");

if (navigator.clipboard) {
  copyButton.hidden = false;
  copyButton.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(caption);
      result.textContent = "Message copied.";
    } catch {
      result.textContent = "Copying was blocked. Select the message above instead.";
    }
  });
}

// Phones only allow sharing straight after a tap, so the file has to be ready beforehand.
async function prepareShare() {
  if (!navigator.canShare) return;
  const response = await fetch(picture.src);
  if (!response.ok || response.headers.get("Content-Type") !== "image/png") return;
  const file = new File([await response.blob()], picture.dataset.filename, { type: "image/png" });
  if (!navigator.canShare({ files: [file], text: caption })) return;
  shareButton.hidden = false;
  shareButton.addEventListener("click", async () => {
    // Some phones drop the text when a picture is shared, so leave it ready to paste.
    navigator.clipboard?.writeText(caption).catch(() => {});
    try {
      await navigator.share({ files: [file], text: caption });
    } catch (error) {
      if (error.name !== "AbortError") {
        result.textContent = "Sharing didn’t work. Save the picture and copy the message instead.";
      }
    }
  });
}
prepareShare().catch(() => {});
