import os,json,base64,requests,yaml
OLLAMA_URL=os.environ.get('OLLAMA_URL','http://localhost:11434')
def load_config():
 p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'config','settings.yaml')
 try:
  with open(p,'r') as f:return yaml.safe_load(f)
 except:return {}
def encode_image(path):
 with open(path,'rb') as f:return base64.b64encode(f.read()).decode('utf-8')
def query_ollama_text(prompt,model='llama3.2:latest',temperature=0.2):
 url=f'{OLLAMA_URL}/api/generate'
 payload={'model':model,'prompt':prompt,'stream':False,'options':{'temperature':temperature}}
 try:
  r=requests.post(url,json=payload,timeout=120);r.raise_for_status();return r.json().get('response','')
 except requests.exceptions.ConnectionError:print(f'[AI_PROVIDER] Cannot connect to Ollama');return None
 except Exception as e:print(f'[AI_PROVIDER] Text error: {e}');return None
def query_ollama_vision(prompt,image_path,model='llava',temperature=0.2):
 url=f'{OLLAMA_URL}/api/generate'
 payload={'model':model,'prompt':prompt,'images':[encode_image(image_path)],'stream':False,'options':{'temperature':temperature}}
 try:
  r=requests.post(url,json=payload,timeout=120);r.raise_for_status();return r.json().get('response','')
 except requests.exceptions.ConnectionError:print(f'[AI_PROVIDER] Cannot connect to Ollama');return None
 except Exception as e:print(f'[AI_PROVIDER] Vision error: {e}');return None
def query_openai(prompt,model=None,image_path=None,api_key=None,endpoint=None):
 config=load_config();oc=config.get('ai_providers',{}).get('openai',{})
 if not api_key:api_key=oc.get('api_key','')
 if not endpoint:endpoint=oc.get('endpoint','https://api.openai.com/v1/chat/completions')
 if not model:model=oc.get('model','gpt-4o')
 if not api_key:print('[AI_PROVIDER] OpenAI API key not configured');return None
 headers={'Authorization':f'Bearer {api_key}','Content-Type':'application/json'}
 msgs=[]
 if image_path:
  msgs.append({'role':'user','content':[{'type':'text','text':prompt},{'type':'image_url','image_url':{'url':f'data:image/png;base64,{encode_image(image_path)}'}}]})
 else:msgs.append({'role':'user','content':prompt})
 try:
  r=requests.post(endpoint,headers=headers,json={'model':model,'messages':msgs,'temperature':0.2},timeout=120);r.raise_for_status()
  return r.json()['choices'][0]['message']['content']
 except Exception as e:print(f'[AI_PROVIDER] OpenAI error: {e}');return None
def query_anthropic(prompt,model=None,image_path=None,api_key=None):
 config=load_config();ac=config.get('ai_providers',{}).get('anthropic',{})
 if not api_key:api_key=ac.get('api_key','')
 if not model:model=ac.get('model','claude-sonnet-4-20250514')
 if not api_key:print('[AI_PROVIDER] Anthropic API key not configured');return None
 endpoint=ac.get('endpoint','https://api.anthropic.com/v1/messages')
 headers={'x-api-key':api_key,'Content-Type':'application/json','anthropic-version':'2023-06-01'}
 content=[]
 if image_path:content.append({'type':'image','source':{'type':'base64','media_type':'image/png','data':encode_image(image_path)}})
 content.append({'type':'text','text':prompt})
 try:
  r=requests.post(endpoint,headers=headers,json={'model':model,'max_tokens':4096,'messages':[{'role':'user','content':content}]},timeout=120);r.raise_for_status()
  return r.json()['content'][0]['text']
 except Exception as e:print(f'[AI_PROVIDER] Anthropic error: {e}');return None
def query_ai(prompt,provider=None,model=None,image_path=None):
 config=load_config()
 if provider=='openai':return query_openai(prompt,model=model,image_path=image_path)
 elif provider=='anthropic':return query_anthropic(prompt,model=model,image_path=image_path)
 elif provider=='ollama':
  if image_path:return query_ollama_vision(prompt,image_path,model=model or 'llava')
  else:return query_ollama_text(prompt,model=model or 'llama3.2:latest')
 result=None
 if image_path:result=query_ollama_vision(prompt,image_path,model=model or 'llava')
 else:result=query_ollama_text(prompt,model=model or 'llama3.2:latest')
 if result:return result
 ap=config.get('ai_providers',{})
 oc=ap.get('openai',{})
 if oc.get('enabled',False) and oc.get('api_key',''):
  result=query_openai(prompt,model=model,image_path=image_path)
  if result:return result
 ac=ap.get('anthropic',{})
 if ac.get('enabled',False) and ac.get('api_key',''):
  result=query_anthropic(prompt,model=model,image_path=image_path)
  if result:return result
 print('[AI_PROVIDER] All providers failed');return None
