#!/usr/bin/env python3
"""Build a small VS Code UI/web extension for explicit, reversible settings repair."""
import argparse
import json
import pathlib
import subprocess
import tempfile

MANIFEST = {
    "name": "josie-settings-agent",
    "displayName": "JOSIE Settings Agent",
    "description": "Inspect and repair selected VS Code settings with rollback.",
    "version": "0.3.0",
    "publisher": "josie-local",
    "engines": {"vscode": "^1.90.0"},
    "categories": ["Other"],
    "extensionKind": ["ui"],
    "main": "./extension.js",
    "browser": "./extension.js",
    "activationEvents": [
        "onCommand:josieSettings.audit",
        "onCommand:josieSettings.repair",
        "onCommand:josieSettings.restore",
        "onCommand:hummie.interact"
    ],
    "contributes": {"commands": [
        {"command": "josieSettings.audit", "title": "JOSIE: Audit Settings"},
        {"command": "josieSettings.repair", "title": "JOSIE: Repair Settings"},
        {"command": "josieSettings.restore", "title": "JOSIE: Restore Settings"},
        {"command": "hummie.interact", "title": "HUMMIE: Interaction Console"}
    ]},
    "capabilities": {"untrustedWorkspaces": {"supported": True}}
}

JS = r"""
const vscode = require('vscode');
const profiles = {
  overlay: {
    'accessibility.hideAccessibleView': true,
    'accessibility.accessibleView.closeOnKeyPress': true,
    'terminal.integrated.accessibleViewFocusOnCommandExecution': false
  },
  lightweight: {
    'workbench.reduceMotion': 'on',
    'editor.minimap.enabled': false,
    'editor.smoothScrolling': false,
    'editor.stickyScroll.enabled': false,
    'terminal.integrated.stickyScroll.enabled': false,
    'terminal.integrated.scrollback': 3000,
    'git.autofetch': false
  }
};
const keys = {...profiles.overlay, ...profiles.lightweight};
const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const snapshotKey = 'josieSettings.rollback';

const HUMMIE_ACTIONS = Object.freeze({
  settings: ['User Settings', 'workbench.action.openSettings'],
  remote: ['Codespaces / Remote Settings', 'workbench.action.openRemoteSettings'],
  workspace: ['Workspace Settings', 'workbench.action.openWorkspaceSettings'],
  shortcuts: ['Keyboard Shortcuts', 'workbench.action.openGlobalKeybindings'],
  explorer: ['File Explorer', 'workbench.view.explorer'],
  terminal: ['Focus existing terminal', 'workbench.action.terminal.focus'],
  audit: ['Audit effective settings', 'josieSettings.audit'],
  repair: ['Repair selected settings', 'josieSettings.repair'],
  restore: ['Restore settings', 'josieSettings.restore']
});
function hummieObserve(api) {
  return {
    ui: api.env.uiKind === api.UIKind.Web ? 'Web' : 'Desktop',
    remote: api.env.remoteName || null,
    trusted: api.workspace.isTrusted,
    folders: (api.workspace.workspaceFolders || []).length,
    visibleEditors: api.window.visibleTextEditors.length,
    activeLanguage: api.window.activeTextEditor?.document.languageId || null,
    activeTerminal: !!api.window.activeTerminal,
    terminalCount: api.window.terminals.length,
    screenshotAvailable: false
  };
}
async function hummieAct(api, action) {
  if (typeof action !== 'string' || !Object.prototype.hasOwnProperty.call(HUMMIE_ACTIONS, action))
    return {status:'blocked', reason:'Unknown action'};
  if (action === 'terminal' && !api.window.activeTerminal)
    return {status:'blocked', reason:'No existing active terminal'};
  const id = HUMMIE_ACTIONS[action][1];
  const available = await api.commands.getCommands(true);
  if (!available.includes(id)) return {status:'unsupported', reason:id};
  await api.commands.executeCommand(id);
  return {status:'dispatched', verification:'Command returned; visual result not verified'};
}
async function hummieConsole(api, output) {
  const before = hummieObserve(api);
  output.appendLine('HUMMIE OBSERVATION: '+JSON.stringify(before));
  const available = await api.commands.getCommands(true);
  const choices = Object.entries(HUMMIE_ACTIONS).filter(([key,v]) =>
    available.includes(v[1]) && (key !== 'terminal' || before.activeTerminal)
  ).map(([id,v]) => ({label:v[0], id}));
  if (!choices.length) { api.window.showWarningMessage('No supported HUMMIE navigation actions.'); return; }
  const selected = await api.window.showQuickPick(choices,{placeHolder:'HUMMIE: choose a UI action'});
  if (!selected) return;
  const result = await hummieAct(api,selected.id);
  output.appendLine('HUMMIE ACTION: '+JSON.stringify(result));
  output.appendLine('HUMMIE OBSERVATION AFTER: '+JSON.stringify(hummieObserve(api)));
  if(result.status !== 'dispatched') api.window.showWarningMessage('HUMMIE: '+result.reason);
}

function activate(context) {
  const output = vscode.window.createOutputChannel('JOSIE Settings');
  let busy = false;
  const config = () => vscode.workspace.getConfiguration();
  function audit() {
    output.clear();
    output.appendLine('VS Code ' + vscode.version);
    output.appendLine('UI: ' + (vscode.env.uiKind === vscode.UIKind.Web ? 'Web' : 'Desktop'));
    output.appendLine('Remote: ' + (vscode.env.remoteName || 'none'));
    output.appendLine('Trusted workspace: ' + vscode.workspace.isTrusted);
    const contexts = [{label:'Window / user / workspace', scope:undefined}];
    for (const folder of vscode.workspace.workspaceFolders || []) {
      contexts.push({label:'Folder: '+folder.name, scope:folder.uri});
      for (const languageId of ['python','javascript','typescript','shellscript','json','jsonc']) {
        contexts.push({label:folder.name+' / '+languageId, scope:{uri:folder.uri,languageId}});
      }
    }
    output.appendLine('Global values may combine local and remote user settings; use the Settings UI for their separate raw values.');
    for (const entry of contexts) {
      const scoped = vscode.workspace.getConfiguration(undefined, entry.scope);
      output.appendLine('=== '+entry.label+' ===');
      for (const key of Object.keys(keys)) {
        const info = scoped.inspect(key);
        output.appendLine(JSON.stringify({
          key, supported: !!info && info.defaultValue !== undefined,
          effective: scoped.get(key), default: info?.defaultValue,
          user: info?.globalValue, workspace: info?.workspaceValue,
          folder: info?.workspaceFolderValue,
          defaultLanguage: info?.defaultLanguageValue,
          userLanguage: info?.globalLanguageValue,
          workspaceLanguage: info?.workspaceLanguageValue,
          folderLanguage: info?.workspaceFolderLanguageValue,
          desired: keys[key], matches: same(scoped.get(key),keys[key])
        }));
      }
    }
    output.appendLine('Separate settings tabs: User, Remote (Codespaces), Workspace and Folder. Also inspect Profiles, Keyboard Shortcuts and Settings Sync if a conflict persists.');
    output.show(true);
  }
  async function exclusive(action) {
    if (busy) { vscode.window.showWarningMessage('JOSIE settings operation already running.'); return; }
    busy = true;
    try { await action(); }
    catch (e) { vscode.window.showErrorMessage('JOSIE settings: ' + String(e)); }
    finally { busy = false; }
  }
  async function repair() {
    if ((context.globalState.get(snapshotKey, [])).length) {
      vscode.window.showWarningMessage('Restore the previous JOSIE changes before applying a new profile.');
      return;
    }
    const choice = await vscode.window.showQuickPick([
      {label:'Fix Accessible View only', id:'overlay'},
      {label:'Lightweight editor only', id:'lightweight'},
      {label:'Both profiles', id:'both'}
    ], {placeHolder:'Choose an explicit settings repair'});
    if (!choice) return;
    const desired = choice.id === 'both' ? keys : profiles[choice.id];
    const ok = await vscode.window.showWarningMessage(
      'Apply selected settings to your VS Code user profile? Other settings and screen-reader support stay unchanged.',
      {modal:true}, 'Apply');
    if (ok !== 'Apply') return;
    const journal = [];
    output.clear();
    for (const [key,value] of Object.entries(desired)) {
      const cfg = config();
      const info = cfg.inspect(key);
      if (!info || info.defaultValue === undefined) {
        output.appendLine('UNSUPPORTED: ' + key);
        continue;
      }
      if (same(cfg.get(key), value)) {
        output.appendLine('ALREADY EFFECTIVE: ' + key);
        continue;
      }
      const item = {key, value, had:info.globalValue !== undefined, old:info.globalValue};
      journal.push(item);
      // Save before writing so even a partial repair has recovery information.
      await context.globalState.update(snapshotKey, journal);
      try {
        await cfg.update(key, value, vscode.ConfigurationTarget.Global);
        output.appendLine((same(config().get(key),value) ? 'VERIFIED EFFECTIVE: ' : 'OVERRIDDEN OR INEFFECTIVE: ') + key);
      } catch (e) {
        output.appendLine('FAILED: ' + key + ' (' + String(e) + ')');
      }
    }
    output.show(true);
    vscode.window.showInformationMessage('JOSIE settings repair finished. Review its output for conflicts.');
  }
  async function restore() {
    const journal = context.globalState.get(snapshotKey, []);
    if (!journal.length) { vscode.window.showInformationMessage('No JOSIE changes to restore.'); return; }
    const remaining = [];
    output.clear();
    for (const item of journal.slice().reverse()) {
      const cfg = config();
      const current = cfg.inspect(item.key)?.globalValue;
      if (same(current,item.had ? item.old : undefined)) {
        output.appendLine('ALREADY RESTORED: ' + item.key); continue;
      }
      if (!same(current,item.value)) {
        output.appendLine('SKIPPED NEWER EDIT: ' + item.key); remaining.push(item); continue;
      }
      try {
        await cfg.update(item.key,item.had ? item.old : undefined,vscode.ConfigurationTarget.Global);
        if (!same(config().inspect(item.key)?.globalValue,item.had ? item.old : undefined)) throw Error('Restore not verified');
        output.appendLine('RESTORED: ' + item.key);
      } catch(e) { remaining.push(item); output.appendLine('RESTORE FAILED: ' + item.key); }
    }
    await context.globalState.update(snapshotKey,remaining);
    output.show(true);
  }
  context.subscriptions.push(output,
    vscode.commands.registerCommand('josieSettings.audit', audit),
    vscode.commands.registerCommand('josieSettings.repair', () => exclusive(repair)),
    vscode.commands.registerCommand('josieSettings.restore', () => exclusive(restore)),
    vscode.commands.registerCommand('hummie.interact', async () => {
      try { await hummieConsole(vscode, output); }
      catch(e) { vscode.window.showErrorMessage('HUMMIE: '+String(e)); }
    }));
}
module.exports = {activate, hummieAct, hummieObserve};
"""

INTERACTION_TEST = r"""

const assert = require('node:assert/strict');
const Module = require('node:module');
const old = Module._load;
Module._load = function(name, ...args) {
  if (name === 'vscode') return {};
  return old.call(this, name, ...args);
};
const {hummieAct, hummieObserve} = require('./extension.js');
const calls = [];
const api = {
  env:{uiKind:2,remoteName:'codespaces'}, UIKind:{Web:2},
  workspace:{isTrusted:true,workspaceFolders:[{}]},
  window:{visibleTextEditors:[],activeTerminal:null,terminals:[]},
  commands:{getCommands:async()=>['workbench.action.openSettings','workbench.action.terminal.focus'],
    executeCommand:async id=>{calls.push(id);}}
};
(async()=>{
  assert.equal(hummieObserve(api).screenshotAvailable,false);
  assert.equal((await hummieAct(api,'settings')).status,'dispatched');
  assert.equal((await hummieAct(api,'__proto__')).status,'blocked');
  assert.equal((await hummieAct(api,'terminal')).status,'blocked');
  assert.equal((await hummieAct(api,'remote')).status,'unsupported');
  api.window.activeTerminal = {};
  assert.equal((await hummieAct(api,'terminal')).status,'dispatched');
  assert.deepEqual(calls,['workbench.action.openSettings','workbench.action.terminal.focus']);
  console.log('HUMMIE interaction tests PASS');
})().catch(e=>{console.error(e);process.exitCode=1;});

"""

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=pathlib.Path, default=pathlib.Path.home()/".josie"/"josie-settings-agent-0.3.0.vsix")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    with tempfile.TemporaryDirectory(prefix="josie-settings-") as td:
        root = pathlib.Path(td)
        (root/"package.json").write_text(json.dumps(MANIFEST, indent=2))
        (root/"extension.js").write_text(JS)
        (root/"README.md").write_text("# JOSIE Settings Agent\n\nExplicit local settings audit, repair and restore. No network calls or screen capture.\n")
        subprocess.run(["node","--check",str(root/"extension.js")],check=True)
        (root/"interaction-test.cjs").write_text(INTERACTION_TEST)
        subprocess.run(["node",str(root/"interaction-test.cjs")],check=True)
        (root/"interaction-test.cjs").unlink()
        assert set(MANIFEST["activationEvents"]) == {"onCommand:"+c["command"] for c in MANIFEST["contributes"]["commands"]}
        print("Manifest and JavaScript syntax checks passed.")
        if a.self_test:
            return
        out = a.output.expanduser().resolve()
        out.parent.mkdir(parents=True,exist_ok=True)
        if out.exists():
            p.error("Output already exists; select another --output path.")
        subprocess.run(["npx","--yes","@vscode/vsce","package","--no-dependencies","--allow-missing-repository","--out",str(out)],cwd=root,check=True)
        print("Built:",out)
        print("Install using VS Code Extensions: Install from VSIX, or try code --install-extension",out)
        print("Then use Command Palette: HUMMIE: Interaction Console; JOSIE: Audit Settings.")
        print("Live browser-host activation and effective settings still require verification.")
if __name__ == "__main__":
    main()
