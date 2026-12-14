# patch6.py - "Quitter l'application" button (closes the app completely)
import pathlib
missing = 0

def edit(path, pairs):
    global missing
    p = pathlib.Path(path)
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if old in s:
            s = s.replace(old, new, 1)
        else:
            missing += 1
            print('!! NON TROUVE dans', path, ':', old[:70])
    p.write_text(s, encoding='utf-8')

edit('app/src/main/java/com/bardh/tecnav/MainActivity.java', [
    ('public class Bridge {', '''public class Bridge {
        @JavascriptInterface
        public void exitApp() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    finishAffinity();
                    android.os.Process.killProcess(android.os.Process.myPid());
                }
            });
        }
'''),
])

edit('app/src/main/assets/ux2.js', [
    ("""'<button id="setClose" style="' + bs + ';margin-top:26px">Fermer</button>';""",
     """'<button id="setClose" style="' + bs + ';margin-top:26px">Fermer</button>' +
    '<button id="setExit" style="' + bs + ';margin-top:26px;background:#5a1d1d">⏻ Quitter l’application</button>';"""),
    ("document.getElementById('setClose').onclick = function () { ov.style.display = 'none'; };",
     "document.getElementById('setClose').onclick = function () { ov.style.display = 'none'; };\n  document.getElementById('setExit').onclick = function () { if (window.Android && Android.exitApp) Android.exitApp(); };"),
])
print('patch6 termine, motifs manquants :', missing)
