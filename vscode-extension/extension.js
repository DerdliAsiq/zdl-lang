const os = require("os");
const path = require("path");
const vscode = require("vscode");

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
  context.subscriptions.push(vscode.commands.registerCommand("zdl.run", run));
};
