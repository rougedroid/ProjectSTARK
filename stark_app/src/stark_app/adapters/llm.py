import base64
import httpx
from pathlib import Path
from ..config import Config
class LLMError(RuntimeError):pass
class Provider:
    def __init__(self,cfg:Config):self.cfg=cfg
    async def answer_pdf(self,system:str,question:str,pdf_path:Path,history:list,provider:str,json_mode:bool=False)->str:
        if provider=='gemini':
            if not self.cfg.gemini_key:raise LLMError('GEMINI_API_KEY is missing')
            contents=[]
            for m in history[-16:]:
                contents.append({'role':'model' if m.role=='assistant' else 'user','parts':[{'text':m.content}]})
            contents.append({'role':'user','parts':[{'text':question},{'inline_data':{'mime_type':'application/pdf','data':base64.b64encode(pdf_path.read_bytes()).decode('ascii')}}]})
            url=f'https://generativelanguage.googleapis.com/v1beta/models/{self.cfg.gemini_model.removeprefix("models/")}:generateContent'
            payload={'systemInstruction':{'parts':[{'text':system}]},'contents':contents,'generationConfig':{'temperature':0.1,'maxOutputTokens':4096}}
            if json_mode: payload['generationConfig']['responseMimeType']='application/json'
            async with httpx.AsyncClient(timeout=httpx.Timeout(120,connect=15)) as client:
                r=await client.post(url,headers={'x-goog-api-key':self.cfg.gemini_key},json=payload)
                if r.is_error:raise LLMError(f'Gemini HTTP {r.status_code}: {r.text[:1400]}')
                data=r.json()
            result=''.join(part.get('text','') for candidate in data.get('candidates',[]) for part in candidate.get('content',{}).get('parts',[]) if not part.get('thought'))
            if not result.strip():raise LLMError('Gemini returned no text: '+str(data.get('promptFeedback',data))[:500])
            return result
        if provider=='ollama':
            import fitz
            with fitz.open(pdf_path) as pdf:
                pages='\n'.join(f'[Page {i+1}] {page.get_text()}' for i,page in enumerate(pdf))
            # Ollama fallback is text-based and bounded; Gemini receives original PDF.
            messages=[{'role':'system','content':system+'\nPDF TEXT:\n'+pages[:self.cfg.max_context_chars]}]
            messages += [{'role':m.role,'content':m.content} for m in history[-16:]]
            messages.append({'role':'user','content':question})
            async with httpx.AsyncClient(timeout=httpx.Timeout(180,connect=10)) as client:
                r=await client.post(self.cfg.ollama_url.rstrip('/')+'/api/chat',json={'model':self.cfg.ollama_model,'stream':False,'messages':messages})
                if r.is_error:raise LLMError(f'Ollama HTTP {r.status_code}: {r.text[:1000]}')
                return r.json()['message']['content']
        raise LLMError('Unknown provider: '+provider)
    async def generate(self,system:str,user:str,provider:str,json_mode:bool=False)->str:
        # Used for symbolic goal parsing.
        async with httpx.AsyncClient(timeout=90) as client:
            if provider=='gemini':
                if not self.cfg.gemini_key:raise LLMError('GEMINI_API_KEY missing')
                gen_cfg={'temperature':0.1,'maxOutputTokens':1024}
                if json_mode:gen_cfg['responseMimeType']='application/json'
                url=f'https://generativelanguage.googleapis.com/v1beta/models/{self.cfg.gemini_model.removeprefix("models/")}:generateContent'
                r=await client.post(url,headers={'x-goog-api-key':self.cfg.gemini_key},json={'systemInstruction':{'parts':[{'text':system}]},'contents':[{'parts':[{'text':user}]}],'generationConfig':gen_cfg})
                if r.is_error:raise LLMError(f'Gemini HTTP {r.status_code}: {r.text[:1000]}')
                return ''.join(p.get('text','') for c in r.json().get('candidates',[]) for p in c.get('content',{}).get('parts',[]) if not p.get('thought'))
            r=await client.post(self.cfg.ollama_url.rstrip('/')+'/api/chat',json={'model':self.cfg.ollama_model,'stream':False,'messages':[{'role':'system','content':system},{'role':'user','content':user}]})
            if r.is_error:raise LLMError(f'Ollama HTTP {r.status_code}: {r.text[:1000]}')
            return r.json()['message']['content']
def parse_json(s):
    import json
    try:return json.loads(s)
    except (ValueError,TypeError):
        a=s.find('{');b=s.rfind('}')
        if a>=0 and b>a:
            try:return json.loads(s[a:b+1])
            except ValueError:pass
    return {}
