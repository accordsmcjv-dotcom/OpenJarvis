"""Safe, local, read-only Evernote ENEX import and search."""
import json, os, re, xml.etree.ElementTree as ET
from html.parser import HTMLParser
MAX_ARCHIVE_BYTES=5*1024*1024
MAX_NOTE_TEXT=100000
class _TextExtractor(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self,data):
        value=re.sub(r"\s+"," ",data or "").strip()
        if value:self.parts.append(value)
def _plain_text(value):
    p=_TextExtractor(); p.feed(value or ""); p.close()
    return " ".join(p.parts)[:MAX_NOTE_TEXT]
def import_enex(directory,filename,content):
    filename=str(filename or "").strip(); content=str(content or "")
    if not filename.lower().endswith(".enex"): raise ValueError("फक्त Evernote .enex फाइल स्वीकारली जाते.")
    if not content or len(content.encode("utf-8"))>MAX_ARCHIVE_BYTES: raise ValueError("ENEX फाइल रिकामी किंवा 5 MB पेक्षा मोठी आहे.")
    try: root=ET.fromstring(content)
    except ET.ParseError as exc: raise ValueError("ENEX XML format वैध नाही.") from exc
    if root.tag!="en-export": raise ValueError("ही वैध Evernote ENEX फाइल नाही.")
    notes=[]
    for node in root.findall("note")[:500]:
        title=(node.findtext("title") or "Untitled").strip()[:500]
        body=_plain_text(node.findtext("content") or "")
        guid=(node.findtext("guid") or "").strip()
        created=(node.findtext("created") or "").strip()
        updated=(node.findtext("updated") or "").strip()
        tags=[x.text.strip()[:100] for x in node.findall("tag") if x.text and x.text.strip()]
        notes.append({"id":guid or title+"|"+created,"title":title,"content":body,"created":created,"updated":updated,"tags":tags})
    path=os.path.join(directory,"evernote_notes.json")
    try:
        with open(path,"r",encoding="utf-8") as stream:saved=json.load(stream)
    except (OSError,ValueError):saved=[]
    if not isinstance(saved,list):saved=[]
    indexed={str(x.get("id")):x for x in saved if isinstance(x,dict)}
    for note in notes:indexed[note["id"]]=note
    result=list(indexed.values())[-10000:]; temp=path+".tmp"
    with open(temp,"w",encoding="utf-8") as stream:json.dump(result,stream,ensure_ascii=False,indent=2)
    os.chmod(temp,0o600);os.replace(temp,path);os.chmod(path,0o600)
    return {"success":True,"imported":len(notes),"total":len(result),"message":str(len(notes))+" Evernote notes SHIVAM मध्ये आयात झाल्या."}
def search_notes(directory,query="",limit=50):
    try:limit=int(limit)
    except (TypeError,ValueError) as exc:raise ValueError("शोध मर्यादा अवैध आहे.") from exc
    if limit<1 or limit>100:raise ValueError("एका शोधात 1 ते 100 नोंदी दाखवा.")
    query=str(query or "").strip()
    if len(query)>200:raise ValueError("शोध 200 अक्षरांपेक्षा मोठा असू नये.")
    try:
        with open(os.path.join(directory,"evernote_notes.json"),"r",encoding="utf-8") as stream:notes=json.load(stream)
    except (OSError,ValueError):notes=[]
    needle=query.casefold()
    found=[x for x in notes if isinstance(x,dict) and (not needle or needle in (str(x.get("title",""))+" "+str(x.get("content",""))+" "+" ".join(x.get("tags",[]))).casefold())]
    return {"success":True,"notes":list(reversed(found))[:limit],"total":min(len(found),limit)}
