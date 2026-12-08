/**
 * Smart Code Analyzer: connects the app to the history CSV in your Google Drive.
 * Paste this whole file into https://script.google.com and deploy it as a web app.
 * Keep SECRET_KEY private.
 */
const FILE_ID = "1XyH25NOVdySg-TC_LwiURriB65FWSMaI";
const SECRET_KEY = "Kn6L2jX_CvBBEynxY4EYB7cMKvhJY3t-nHH1PSbjt2Y";

/** Run this once from the editor to allow the script to use your file. */
function testConnection() {
  Logger.log("Connected to: " + DriveApp.getFileById(FILE_ID).getName());
}

function doPost(e) {
  try {
    const request = JSON.parse(e.postData.contents);
    if (request.key !== SECRET_KEY) {
      return reply({ ok: false, error: "wrong key" });
    }
    const file = DriveApp.getFileById(FILE_ID);

    if (request.action === "read") {
      return reply({ ok: true, content: file.getBlob().getDataAsString("UTF-8") });
    }

    if (request.action === "write") {
      const content = request.content;
      // refuse anything that is not our CSV, so the file cannot be wiped by mistake
      if (typeof content !== "string" ||
          content.replace(/^\uFEFF/, "").indexOf("id,timestamp,") !== 0) {
        return reply({ ok: false, error: "content is not a history CSV" });
      }
      const lock = LockService.getScriptLock();
      lock.waitLock(20000);
      try {
        file.setContent(content);
      } finally {
        lock.releaseLock();
      }
      return reply({ ok: true });
    }

    return reply({ ok: false, error: "unknown action" });
  } catch (error) {
    return reply({ ok: false, error: String(error) });
  }
}

function reply(data) {
  return ContentService.createTextOutput(JSON.stringify(data))
    .setMimeType(ContentService.MimeType.JSON);
}
