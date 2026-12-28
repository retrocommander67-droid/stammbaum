"""Prüft index.html gegen eine nachgebaute Datenbank, nie gegen die echte.
Aufruf: python test/test_stammbaum.py [Pfad zu index.html]"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

SEITE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent.parent / 'index.html')
FAKE = r"""
const L=(id,vorname,v={})=>({id,name:vorname+' Test',vorname,nachname:'Test',zweitnamen:'',geburtsname:'',beruf:'',geburtsort:'',wohnort:'',sterbeort:'',ort:'',geboren:'',gestorben:'',foto_pfad:null,eltern:[],partner:[],eltern_art:{},partner_art:{},...v});
window.DBT={personen:[L('oma','Oma',{partner:['opa'],partner_art:{opa:'verheiratet'}}),L('opa','Opa',{partner:['oma'],partner_art:{oma:'verheiratet'}}),L('kind','Kind',{eltern:['oma','opa'],eltern_art:{oma:'leiblich'}}),L('enkel','Enkel',{eltern:['kind']})],
 beitraege:[{id:'b1',person_id:'oma',autor_id:'ich',autor_name:'Ich',text:'mein Text',erstellt_am:'2026-01-01T00:00:00Z'},{id:'b2',person_id:'oma',autor_id:'fremd',autor_name:'Fremd',text:'fremder Text',erstellt_am:'2026-01-02T00:00:00Z'}],
 profiles:[{id:'ich',name:'Ich',rolle:window.ROLLE}]};
window.SPERRE=null;
const kopie=x=>JSON.parse(JSON.stringify(x));
function from(t){let op='select',v,f=()=>true,einzeln=false;const q={select:()=>q,order:()=>q,eq:(k,x)=>{f=r=>r[k]===x;return q},single:()=>{einzeln=true;return q},
 insert:x=>{op='insert';v=x;return q},upsert:x=>{op='upsert';v=x;return q},update:x=>{op='update';v=x;return q},delete:()=>{op='delete';return q},
 then:(j,n)=>Promise.resolve().then(()=>{const T=DBT[t];if(SPERRE===t+':'+op)return{data:null,error:{message:'gesperrt'}};
  if(op==='select'){const d=kopie(T.filter(f));return{data:einzeln?d[0]:d,error:null,count:window.ZAHL||d.length}}
  if(op==='insert'){const a=[].concat(v).map(x=>({autor_id:'ich',erstellt_am:new Date().toISOString(),...kopie(x)}));T.push(...a);return{data:a,error:null}}
  if(op==='upsert'){for(const x of v){const i=T.findIndex(r=>r.id===x.id);i<0?T.push(kopie(x)):Object.assign(T[i],kopie(x))}return{data:v,error:null}}
  let z=T.filter(f);const admin=ROLLE==='admin'&&!window.ENTZOGEN;
  if(op==='delete'&&t==='personen'&&!admin)z=[];
  if(t==='beitraege')z=z.filter(r=>r.autor_id==='ich'||op==='delete'&&admin);
  if(op==='update')z.forEach(r=>Object.assign(r,kopie(v)));else DBT[t]=T.filter(r=>!z.includes(r));
  return{data:kopie(z),error:null}}).then(j,n)};return q}
window.supabase={createClient:()=>({from,storage:{from:()=>({createSignedUrls:async()=>({data:[]}),remove:async()=>({}),upload:async()=>({}),download:async f=>({data:f==='weg.jpg'?null:new Blob(['bild'],{type:'image/jpeg'})})})},
 auth:{getSession:async()=>({data:{session:{}}}),getUser:async()=>({data:{user:{id:'ich',email:'x'}}}),signOut:async()=>{}}})};
"""
fehler = []
def pruefe(name, gut):
    print(('ok     ' if gut else 'FEHLER ') + name)
    if not gut: fehler.append(name)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    def seite(rolle='admin', bibliothek=True, cloud=True):
        s = b.new_context(viewport={'width': 1300, 'height': 850}).new_page()
        s.set_default_timeout(5000)
        s.js = []; s.meld = []
        s.on('pageerror', lambda e: s.js.append(str(e)))
        s.on('dialog', lambda d: (s.meld.append(d.message), d.accept()))
        cfg = "{SUPABASE_URL:'https://fake.invalid',SUPABASE_KEY:'x'}" if cloud else '{}'
        def antwort(r):
            u = r.request.url
            if u == 'https://stammbaum.test/': r.fulfill(body=SEITE.read_text('utf-8'), content_type='text/html; charset=utf-8')
            elif u.endswith('config.js'): r.fulfill(body=f"window.STB_CONFIG={cfg};window.ROLLE='{rolle}'", content_type='text/javascript')
            elif 'supabase-js' in u and bibliothek: r.fulfill(body=FAKE, content_type='text/javascript')
            else: r.abort()
        s.route('**/*', antwort)
        s.goto('https://stammbaum.test/')
        return s
    def fall(name, fn):
        try: fn()
        except Exception as e: pruefe(f'{name}: {str(e).splitlines()[0]}', False)
    def zeige(s, i):
        s.wait_for_selector('#k' + i); s.evaluate('i=>waehle(i)', i)
    P = lambda s, i: s.evaluate('i=>DBT.personen.find(p=>p.id===i)', i)
    werte = lambda s, sel: s.eval_on_selector_all(sel + ' option', 'o=>o.map(x=>x.value).filter(Boolean)')

    def loeschen():
        s = seite(); zeige(s, 'kind'); s.click('#del'); s.wait_for_timeout(200)
        pruefe('Admin löscht Person, Verweise sind weg', P(s, 'kind') is None and P(s, 'enkel')['eltern'] == [] and not s.js)
        s = seite(); zeige(s, 'kind'); s.evaluate('window.ENTZOGEN=true'); s.click('#del'); s.wait_for_timeout(200)
        pruefe('Verweigertes Löschen lässt Verknüpfungen heil', P(s, 'enkel')['eltern'] == ['kind'])
        pruefe('Verweigertes Löschen wird gemeldet, Person bleibt sichtbar', len(s.meld) > 1 and s.locator('#kkind').count() == 1)
    def sichern():
        s = seite(); s.wait_for_selector('#koma'); s.evaluate("DBT.personen[0].foto_pfad='oma.jpg';DBT.personen[1].foto_pfad='weg.jpg'")
        with s.expect_download() as d: s.click('#sichern')
        j = json.loads(pathlib.Path(d.value.path()).read_text('utf-8'))
        pruefe('Sicherung enthält Personen, Beiträge und Fotos', len(j['personen']) == 4 and len(j['beitraege']) == 2 and j['fotos'] == {'oma.jpg': 'data:image/jpeg;base64,YmlsZA=='})
        pruefe('Fehlendes Foto wird gemeldet', any('1 Foto' in m for m in s.meld))
        s.evaluate('window.ZAHL=1500'); s.click('#sichern'); s.wait_for_timeout(300)
        pruefe('Unvollständige Sicherung bricht ab', any('fehlgeschlagen' in m for m in s.meld) and s.locator('#sichern').is_enabled())
        s = seite('mitglied'); s.wait_for_selector('#koma'); pruefe('Sicherung nur für Admin', s.locator('#sichern').is_hidden())
    def kreis():
        s = seite(); zeige(s, 'oma'); pruefe('Nachfahren nicht als Eltern wählbar', not {'kind', 'enkel'} & set(werte(s, '#addE')))
        pruefe('Nachfahren nicht als Partner wählbar', not {'kind', 'enkel'} & set(werte(s, '#addP')))
        zeige(s, 'enkel'); pruefe('Vorfahren nicht als Kind wählbar', not {'kind', 'oma', 'opa'} & set(werte(s, '#addK')))
        pruefe('Großeltern bleiben als Eltern wählbar (Adoption)', 'oma' in werte(s, '#addE'))
    def beitraege():
        s = seite('mitglied'); zeige(s, 'oma')
        pruefe('Mitglied darf nur eigenen Beitrag ändern/löschen', s.locator('[data-be]').count() == 1 and s.locator('[data-bl]').count() == 1)
        s.click('[data-be]'); s.fill('.beitrag textarea', 'neu\n<b>x</b>'); s.click('.beitrag .p'); s.wait_for_timeout(200)
        pruefe('Beitrag geändert, HTML bleibt Text', s.evaluate("DBT.beitraege[0].text") == 'neu\n<b>x</b>' and s.locator('.beitrag b').count() == 0)
        s.click('[data-bl]'); s.wait_for_timeout(200)
        pruefe('Beitrag gelöscht', s.evaluate("DBT.beitraege.map(b=>b.id).join()") == 'b2' and s.locator('.beitrag').count() == 1)
        s.fill('#bt', 'wichtig'); s.evaluate("SPERRE='beitraege:insert'"); s.click('#bb'); s.wait_for_timeout(200)
        pruefe('Fehlgeschlagener Beitrag geht nicht verloren', s.input_value('#bt') == 'wichtig' and s.locator('.beitrag').count() == 1)
        s.evaluate("SPERRE=null"); s.click('#bb'); s.wait_for_timeout(200)
        pruefe('Beitrag angelegt', s.locator('.beitrag').count() == 2)
    def gleichzeitig():
        s = seite(); zeige(s, 'oma'); s.evaluate("DBT.personen[0].beruf='Von anderen ergänzt'")
        s.click('#ed'); s.fill('#wo', 'Hof'); s.press('#wo', 'Enter'); s.wait_for_timeout(200)
        pruefe('Enter im Dialog speichert', P(s, 'oma')['wohnort'] == 'Hof')
        if P(s, 'oma')['wohnort'] != 'Hof': s.click('#ed'); s.fill('#wo', 'Hof'); s.click('#ok'); s.wait_for_timeout(200)
        pruefe('Änderung anderer bleibt erhalten', P(s, 'oma')['beruf'] == 'Von anderen ergänzt')
        s.evaluate("SPERRE='personen:update'"); s.click('#ed'); s.fill('#wo', 'Falsch'); s.click('#ok'); s.wait_for_timeout(300)
        pruefe('Nach Speicherfehler zeigt die Seite den echten Stand', 'Falsch' not in s.inner_text('#seitebody'))
    def anlegen():
        s = seite(); zeige(s, 'oma'); s.click('#nk'); s.fill('#vn', 'Neu'); s.click('#ok'); s.wait_for_timeout(300)
        n = s.evaluate("DBT.personen.find(p=>p.vorname==='Neu')")
        pruefe('Neues Kind mit beiden Eltern', n and set(n['eltern']) == {'oma', 'opa'})
        s.click('#neu'); s.click('dialog >> text=Abbrechen'); pruefe('Abbrechen schließt den Dialog', not s.is_visible('#dlg'))
        zeige(s, 'enkel'); s.click('#np'); s.fill('#vn', 'Lieb'); s.click('#ok'); s.wait_for_timeout(300)
        q = s.evaluate("DBT.personen.find(p=>p.vorname==='Lieb')")
        pruefe('Neuer Partner beidseitig gespeichert', q and q['partner'] == ['enkel'] and P(s, 'enkel')['partner'] == [q['id']])
        s.on('dialog', lambda d: None); s.click('.chip [data-del^="p:"]'); s.wait_for_timeout(200)
        pruefe('Partner beidseitig gelöst', P(s, 'enkel')['partner'] == [] and not s.js)
    def netz():
        s = seite(bibliothek=False); s.wait_for_timeout(300)
        pruefe('Ohne Bibliothek kein stiller Demo-Modus', not s.is_visible('#app') and 'Keine Verbindung' in s.inner_text('#le'))
        s = seite(cloud=False, bibliothek=False); s.click('#beispiel'); s.wait_for_timeout(400)
        pruefe('Demo-Modus läuft', s.locator('.karte').count() == 7 and not s.js)
        s.click('#del'); s.wait_for_timeout(200); s.reload(); s.wait_for_selector('.karte')
        pruefe('Demo-Modus speichert', s.locator('.karte').count() == 6 and not s.js)
        s.screenshot(path=str(pathlib.Path(sys.argv[2]) / 'demo.png')) if len(sys.argv) > 2 else None
    def dna():
        s = seite()
        s.evaluate("""()=>{const n=(id,eltern=[],art={},partner=[])=>L(id,id,{eltern,eltern_art:art,partner});
          DBT.personen=[n('oma',[],{},['opa']),n('opa',[],{},['oma']),n('vater',['oma','opa'],{},['mutter']),n('mutter',[],{},['vater','stiefvater']),n('stiefvater',[],{},['mutter']),
           n('tante',['oma','opa'],{},['onkel']),n('onkel',[],{},['tante']),n('cousin',['tante','onkel']),n('ich',['vater','mutter','stiefvater'],{stiefvater:'stief'},['frau']),n('frau',[],{},['ich']),
           n('halb',['mutter','stiefvater']),n('kind',['ich','frau']),n('adoptiert',['ich','frau'],{ich:'adoptiv',frau:'adoptiv'})];return laden().then(()=>render(true))}""")
        zeige(s, 'ich'); s.wait_for_timeout(300)
        menge = lambda k: set(s.eval_on_selector_all('.karte.' + k, 'e=>e.map(x=>x.dataset.id)'))
        pruefe('Pfad: leibliche Vorfahren und Nachkommen', menge('pfad') == {'oma', 'opa', 'vater', 'mutter', 'kind'})
        pruefe('Blass: nur wer keine gemeinsame DNA hat', menge('fern') == {'stiefvater', 'onkel', 'frau', 'adoptiert'})
        pruefe('Hervorgehobene Linien: Vater, ich, Kind', s.locator('#svg [data-pfad]').count() == 3)
        for d in ('modern', 'ornament', 'natur', 'klar', 'pastell'):
            s.select_option('#design', d); s.wait_for_timeout(350)
            pruefe(f'Blasse Karten bleiben sichtbar ({d})', s.eval_on_selector('.karte.fern', 'e=>+getComputedStyle(e).opacity') == .4)
            if len(sys.argv) > 2: s.locator('#stage').screenshot(path=str(pathlib.Path(sys.argv[2]) / f'dna_{d}.png'))
        s.fill('#q', 'onkel'); pruefe('Suche hat Vorrang vor dem Abdunkeln', not menge('fern') and 'onkel' not in menge('dim')); s.fill('#q', '')
        s.evaluate("waehle('frau')"); pruefe('Andere Person, anderer Pfad', menge('pfad') == {'kind'})
        s.click('#alle'); s.wait_for_timeout(200)
        pruefe('Aufheben zeigt wieder alle normal', not menge('pfad') | menge('fern') | menge('sel') and not s.is_visible('#banner') and not s.js)
    for f in (loeschen, sichern, kreis, beitraege, gleichzeitig, anlegen, netz, dna): fall(f.__name__, f)
    b.close()
print(f'{len(fehler)} Fehler'); sys.exit(bool(fehler))
