// Optional Adobe Animate JSFL helper: converts a binary or modern .fla into an XFL folder for StoryCutout inspection.
// Usage in Adobe Animate: fl.runScript("file:///E:/StoryCutoutStudio/scripts/jsfl/extract_fla.jsfl");
(function () {
  var flaUri = fl.browseForFileURL("open", "Select Adobe Animate FLA reference (e.g. arjun -1.fla)");
  if (!flaUri) return;
  var outFolder = fl.browseForFolderURL("Select XFL output folder (e.g. knowledge/character_references/arjun/extracted)");
  if (!outFolder) return;
  var doc = fl.openDocument(flaUri);
  if (!doc) {
    fl.trace("StoryCutout: Could not open " + flaUri);
    return;
  }
  doc.saveAsXFL(outFolder + "/DOMDocument.xfl");
  fl.trace("StoryCutout: Exported XFL to " + outFolder);
})();
