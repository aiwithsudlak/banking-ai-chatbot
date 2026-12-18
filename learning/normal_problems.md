1. vscode autocomplete not working : 
    select interpreter using trl+Shift+P select jupyter as well as python interpereter 

    1. Open VS Code Settings (Ctrl+,).
    2. Search for suggestOnTriggerCharacters and make sure Editor: Suggest On Trigger Characters is checked.
    3. Search for python.languageServer and make sure it is set to Default or Pylance.

    press ctrl+P and type L 
    ext install Continue.continue
    ext install christian-kohler.path-intellisense
    ext install GitHub.copilot

    Open your settings JSON (Ctrl+Shift+P → Preferences: Open User Settings (JSON)) and add these four settings:
    "python.languageServer": "Pylance",
    "python.analysis.autoImportCompletions": true,
    "python.analysis.indexing": true,
    "editor.quickSuggestions": {
        "other": "on",
        "comments": "off",
        "strings": "off"
    }