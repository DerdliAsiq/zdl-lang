const os = require("os");
const path = require("path");
const vscode = require("vscode");
const { LanguageClient } = require("vscode-languageclient/node");

let client;

async function startServer() {
  if (!vscode.workspace.isTrusted) return;
  await stopServer();
  const command = vscode.workspace.getConfiguration("zdl").get("executable");
  // cwd ev dizini: Windows, çalışma klasöründeki sahte bir zdl.exe'yi seçmesin
  const current = new LanguageClient("zdl", "ZDL",
    { command, args: ["lsp"], options: { cwd: os.homedir() } },
    { documentSelector: [{ language: "zdl" }] });
  client = current;
  try {
    await current.start();
  } catch {
    if (client === current) client = undefined;
    vscode.window.showWarningMessage(
      `ZDL dil sunucusu başlatılamadı: "${command}". ` +
      "ZDL 0.3.0 veya yenisi kurulu mu? Yolunu zdl.executable ayarına yazın.");
  }
}

async function stopServer() {
  const old = client;
  client = undefined;
  await old?.stop().catch(() => {});
}

async function run() {
  const doc = vscode.window.activeTextEditor?.document;
  if (!vscode.workspace.isTrusted || doc?.languageId !== "zdl") return;
  // Kaydedilmemiş yeni dosyada save() konum sorar; vazgeçilirse çalıştırma
  if ((doc.isDirty || doc.isUntitled) && !(await doc.save())) return;
  const file = vscode.window.activeTextEditor.document.uri;
  if (file.scheme !== "file") {
    vscode.window.showErrorMessage("ZDL yalnızca diskteki dosyaları çalıştırabilir.");
    return;
  }

  const exe = vscode.workspace.getConfiguration("zdl", file).get("executable");
  const folder = vscode.workspace.getWorkspaceFolder(file);
  const task = new vscode.Task(
    { type: "zdl" },
    folder ?? vscode.TaskScope.Global,
    path.basename(file.fsPath),
    "zdl",
    // Kabuk kullanılmaz: dosya adındaki özel karakterler komut olarak yorumlanamaz.
    // Klasör açık değilken VS Code ev dizini dışında bir cwd'yi reddeder.
    new vscode.ProcessExecution(exe, ["run", file.fsPath], {
      cwd: folder?.uri.fsPath ?? os.homedir(),
    }),
  );
  task.presentationOptions = { clear: true };
  return vscode.tasks.executeTask(task);
}

exports.activate = (context) => {
  // Yeniden başlatmalar üst üste binmesin
  let queue = Promise.resolve();
  const restart = () => (queue = queue.then(startServer));
  context.subscriptions.push(
    vscode.commands.registerCommand("zdl.run", run),
    vscode.workspace.onDidGrantWorkspaceTrust(restart),
    vscode.workspace.onDidChangeConfiguration((e) => {
      if (e.affectsConfiguration("zdl.executable")) restart();
    }),
  );
  restart(); // beklenmez: sunucu yoksa da "Çalıştır" komutu kullanılabilir
};

exports.deactivate = stopServer;
