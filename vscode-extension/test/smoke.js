// Gerçek VS Code içinde çalışır; komut için INSTALL.md §5'e bakın.
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const vscode = require("vscode");

async function runActive() {
  const exit = new Promise((resolve, reject) => {
    setTimeout(() => reject(new Error("program 15 saniyede bitmedi")), 15000);
    const sub = vscode.tasks.onDidEndTaskProcess((e) => {
      sub.dispose();
      resolve(e.exitCode);
    });
  });
  await vscode.commands.executeCommand("zdl.run");
  return exit;
}

exports.run = async () => {
  // Boşluk ve özel karakterler kabukta yorumlanmamalı
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "zdl a&b "));
  const file = path.join(dir, "ana $x.zd");
  fs.writeFileSync(file, "\n");
  try {
    const doc = await vscode.workspace.openTextDocument(file);
    assert.strictEqual(doc.languageId, "zdl");
    const editor = await vscode.window.showTextDocument(doc);
    assert.strictEqual(editor.options.insertSpaces, true);
    assert.strictEqual(editor.options.tabSize, 4);

    // Kaydedilmemiş değişiklik çalıştırmadan önce kaydedilmeli
    await editor.edit((e) => e.insert(new vscode.Position(0, 0),
      "sys.exit(7)\n"));
    await vscode.workspace.getConfiguration("zdl").update(
      "executable", process.env.ZDL_EXE, vscode.ConfigurationTarget.Global);
    assert.strictEqual(await runActive(), 7);

    // Dil sunucusu: hata gösterimi, tamamlama, tanıma gitme, biçimlendirme
    const lsp = await vscode.workspace.openTextDocument({
      language: "zdl", content: "let sayi = 1\nif true:\n  print(sayi)\nprint(yok)\n" });
    await vscode.window.showTextDocument(lsp);
    const problems = () => vscode.languages.getDiagnostics(lsp.uri);
    for (let i = 0; i < 100 && !problems().length; i++) {
      await new Promise((resolve) => setTimeout(resolve, 100));
    }
    assert.deepStrictEqual(problems().map((d) => [d.range.start.line, d.source]), [[3, "zdl"]]);
    const at = new vscode.Position(2, 9);
    const query = (command, ...args) =>
      vscode.commands.executeCommand(`vscode.execute${command}`, lsp.uri, ...args);
    const items = (await query("CompletionItemProvider", at)).items.map((i) => i.label);
    assert.ok(items.includes("sayi") && items.includes("math"));
    const [target] = await query("DefinitionProvider", at);
    assert.strictEqual((target.targetRange ?? target.range).start.line, 0);
    const edits = await query("FormatDocumentProvider", { tabSize: 4, insertSpaces: true });
    assert.ok(edits.length > 0);

    // Tırnak içeren ad komut çalıştıramamalı
    const evil = path.join(dir, "a';touch kacti;'.zd");
    fs.writeFileSync(evil, "sys.exit(5)\n");
    await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(evil));
    assert.strictEqual(await runActive(), 5);
    assert.ok(!fs.existsSync(path.join(dir, "kacti")));

    // Blok açan satırdan sonra Enter girintiyi artırır
    const blank = await vscode.workspace.openTextDocument({ language: "zdl", content: "if true:" });
    await vscode.window.showTextDocument(blank);
    await vscode.commands.executeCommand("cursorEnd");
    await vscode.commands.executeCommand("type", { text: "\n" });
    assert.strictEqual(blank.getText().replace("\r", ""), "if true:\n    ");
    console.log("SMOKE OK");
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
};
