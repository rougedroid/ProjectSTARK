from pathlib import Path
import os,uuid,asyncio,json
import httpx
from fastapi import FastAPI,UploadFile,File,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from .config import Config
from .contracts import Query
from .orchestrator import Orchestrator
from .adapters.ingest import Ingest
cfg=Config();cfg.data_dir.mkdir(parents=True,exist_ok=True)
app=FastAPI(title='ProjectSTARK',version='0.1.0')
orch=Orchestrator(cfg)
static=Path(__file__).parent/'static'
app.mount('/assets',StaticFiles(directory=static),name='assets')
@app.get('/')
def index():return FileResponse(static/'index.html')
@app.get('/api/status')
async def status():
    result={'neo4j':False,'ollama':False,'gemini':bool(cfg.gemini_key)}
    try:result['neo4j']=await asyncio.to_thread(orch.graph.health)
    except Exception:pass
    try:
        async with httpx.AsyncClient(timeout=3) as client:result['ollama']=(await client.get(cfg.ollama_url.rstrip('/')+'/api/tags')).status_code==200
    except Exception:pass
    return result
@app.get('/api/documents')
async def documents():
    return orch.docs.list()
@app.post('/api/chat')
async def chat(q:Query):return await orch.answer(q)
@app.post('/api/upload')
async def upload(file:UploadFile=File(...)):
    if not file.filename or not file.filename.lower().endswith('.pdf'):raise HTTPException(400,'Only PDF files accepted')
    dest=cfg.data_dir/'documents';dest.mkdir(parents=True,exist_ok=True)
    document_id='upload_'+uuid.uuid4().hex[:16];path=dest/(document_id+'.pdf')
    size=0
    try:
        with path.open('wb') as out:
            while chunk:=await file.read(1024*1024):
                size+=len(chunk)
                if size>14*1024*1024:raise HTTPException(413,'PDF exceeds 14 MiB inline limit')
                out.write(chunk)
        if path.read_bytes()[:5]!=b'%PDF-':raise HTTPException(400,'Not a PDF')
    except Exception:
        path.unlink(missing_ok=True);raise
    labels=cfg.data_dir/'uploads.json'
    names=json.loads(labels.read_text()) if labels.exists() else {}
    names[document_id]=file.filename
    labels.write_text(json.dumps(names))
    return {'upload_id':document_id,'filename':file.filename,'bytes':size,'message':'Uploaded and ready for direct PDF chat. Ingestion is optional.'}
class IngestRequest(BaseModel):
    upload_id:str
    max_clauses:int|None=3
    revision:str|None=None
@app.post('/api/ingest')
async def ingest(req:IngestRequest):
    path=orch.docs.path(req.upload_id)
    if path is None:raise HTTPException(404,'Uploaded PDF not found')
    if req.max_clauses is not None and not 1<=req.max_clauses<=10000:raise HTTPException(400,'Invalid clause limit')
    try:
        result=await asyncio.to_thread(Ingest(cfg).run,str(path),req.max_clauses,req.revision)
        mapping=cfg.data_dir/'document_map.json'
        links=json.loads(mapping.read_text()) if mapping.exists() else {}
        links[result['document_id']]=req.upload_id
        mapping.write_text(json.dumps(links))
        return result
    except Exception as exc:raise HTTPException(500,str(exc))
