import json
import httpx
from ..config import Config
class LLMError(RuntimeError): pass
class Provider:
    def __init__(self,cfg:Config):self.cfg=cfg
    async def generate(self,system:str,user:str,provider:str)->str:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(120,connect=8)) as client:
                if provider=='gemini':
                    if not self.cfg.gemini_key: raise LLMError('GEMINI_API_KEY is not configured')
                    url=f'https://generativelanguage.googleapis.com/v1beta/models/{self.cfg.gemini_model}:generateContent'
                    r=await client.post(url,headers={'x-goog-api-key':self.cfg.gemini_key},json={'systemInstruction':{'parts':[{'text':system}]},'contents':[{'role':'user','parts':[{'text':user}]}],'generationConfig':{'temperature':0.1,'maxOutputTokens':2400}})
                    r.raise_for_status()
                    return ''.join(p.get('text','') for c in r.json().get('candidates',[]) for p in c.get('content',{}).get('parts',[]))
                if provider=='ollama':
                    r=await client.post(self.cfg.ollama_url.rstrip('/')+'/api/chat',json={'model':self.cfg.ollama_model,'stream':False,'messages':[{'role':'system','content':system},{'role':'user','content':user}],'options':{'temperature':0.1,'num_predict':1800}})
                    r.raise_for_status();return r.json()['message']['content']
                raise LLMError('Unknown LLM provider')
        except (httpx.HTTPError,KeyError,ValueError) as exc:raise LLMError(str(exc)) from exc

def parse_json(text:str)->dict:
    try:return json.loads(text)
    except json.JSONDecodeError:
        a=text.find('{');b=text.rfind('}')
        if a>=0 and b>a:
            try:return json.loads(text[a:b+1])
            except json.JSONDecodeError:pass
    return {'answer':text,'citations':[],'structured':{}}
