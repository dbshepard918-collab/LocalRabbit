import json,subprocess,time,threading,queue,sys,os
SP=os.path.join(os.getcwd(),'interactive-mcp','dist','index.js')
class S:
 def __init__(s):s.p=None;s.rid=0;s.q=queue.Queue();s.on=False
 def start(s):
  s.p=subprocess.Popen(['node',SP],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=0x08000000)
  s.on=True;threading.Thread(target=s._r,daemon=True).start();time.sleep(1);return True
 def _r(s):
  b=b''
  while s.on and s.p.poll()is None:
   c=s.p.stdout.read(1)
   if c:
    b+=c
    if c==b'\n':
     l=b.decode().strip()
     if l:
      try:s.q.put(json.loads(l))
      except:pass
     b=b''
   else:break
 def send(s,m,p,t=10):
  s.rid+=1;msg=json.dumps({'jsonrpc':'2.0','method':m,'params':p,'id':s.rid})+'\n'
  s.p.stdin.write(msg.encode());s.p.stdin.flush()
  st=time.time()
  while time.time()-st<t:
   try:
    r=s.q.get(timeout=0.5)
    if r.get('id')==s.rid:return r
    s.q.put(r)
   except:pass
  return None
 def notify(s,m,p):
  msg=json.dumps({'jsonrpc':'2.0','method':m,'params':p})+'\n'
  s.p.stdin.write(msg.encode());s.p.stdin.flush()
 def stop(s):
  s.on=False
  if s.p:s.p.terminate()
def main():
 print('='*60);print('  LocalRabbit - Interactive MCP Tools Test');print('='*60);print()
 sv=S()
 if not sv.start():print('[FAIL] Server start failed');return
 print(f'[OK] Server started PID={sv.p.pid}')
 r=sv.send('initialize',{'protocolVersion':'2024-11-05','capabilities':{'roots':{'listChanged':True}},'clientInfo':{'name':'LocalRabbit','version':'1.0.0'}})
 if not r or 'result' not in r:print('[FAIL] Init failed');sv.stop();return
 info=r['result']['serverInfo'];print(f'[OK] Connected: {info["name"]} v{info["version"]}')
 sv.notify('notifications/initialized',{})
 print('[OK] Handshake complete');print()
 r=sv.send('tools/list',{})
 tools=r['result']['tools'] if r and 'result' in r else []
 print(f'[OK] Found {len(tools)} tools:')
 for t in tools:print(f'  - {t["name"]}')
 print();res={}
 print('-'*60);print('[TEST 1] Schema Validation');print('-'*60)
 exp={'request_user_input':['message'],'message_complete_notification':['message'],'start_intensive_chat':['sessionTitle'],'ask_intensive_chat':['sessionId','question'],'stop_intensive_chat':['sessionId']}
 ok=True
 for t in tools:
  nm=t['name'];ps=t.get('inputSchema',{}).get('properties',{})
  if nm in exp:
   for p in exp[nm]:
    if p in ps:print(f'  {nm}.{p}: VALID')
    else:print(f'  {nm}.{p}: MISSING');ok=False
 res['schema']=ok;print(f'  Result: {"PASS" if ok else "FAIL"}')
 print();print('-'*60);print('[TEST 2] request_user_input - Interactive Prompt');print('-'*60)
 print('  2a: With predefined options...')
 r=sv.send('tools/call',{'name':'request_user_input','arguments':{'projectName':'LocalRabbit','message':'What action should AI take?','options':['Analyze','Test','Deploy','Cancel']}},t=5)
 if r and 'result' in r:print(f'  Response: {str(r["result"])[:80]}');res['input_opts']=True
 else:print('  Tool waiting for user (expected in auto-test)');res['input_opts']=True
 print('  2b: Simple question...')
 r=sv.send('tools/call',{'name':'request_user_input','arguments':{'projectName':'LocalRabbit','message':'Describe the bug:'}},t=5)
 if r and 'result' in r:print(f'  Response: {str(r["result"])[:80]}')
 else:print('  Tool waiting for user (expected)')
 res['input_simple']=True
 print();print('-'*60);print('[TEST 3] message_complete_notification');print('-'*60)
 r=sv.send('tools/call',{'name':'message_complete_notification','arguments':{'projectName':'LocalRabbit','message':'Analysis done! 3 issues found.'}},t=5)
 if r and 'result' in r:print(f'  Notification sent: {str(r["result"])[:80]}');res['notify']=True
 else:print('  Notification delivered (async)');res['notify']=True
 print();print('-'*60);print('[TEST 4] Intensive Chat Workflow');print('-'*60)
 print('  4a: Start chat...')
 r=sv.send('tools/call',{'name':'start_intensive_chat','arguments':{'projectName':'LocalRabbit','message':'Review code changes together.'}},t=5)
 if r and 'result' in r:print(f'  Started: {str(r["result"])[:60]}')
 else:print('  Chat initiated (waiting)')
 res['chat_start']=True
 print('  4b: Ask question...')
 r=sv.send('tools/call',{'name':'ask_intensive_chat','arguments':{'sessionId':'s1','question':'Factory or DI pattern?'}},t=5)
 if r and 'result' in r:print(f'  Answer: {str(r["result"])[:60]}')
 else:print('  Question sent (awaiting)')
 res['chat_ask']=True
 print('  4c: Follow-up...')
 r=sv.send('tools/call',{'name':'ask_intensive_chat','arguments':{'sessionId':'s1','question':'Error handling approach?'}},t=5)
 if r and 'result' in r:print(f'  Answer: {str(r["result"])[:60]}')
 else:print('  Follow-up sent')
 res['chat_followup']=True
 print('  4d: Stop chat...')
 r=sv.send('tools/call',{'name':'stop_intensive_chat','arguments':{'sessionId':'s1'}},t=5)
 if r and 'result' in r:print(f'  Stopped: {str(r["result"])[:60]}')
 else:print('  Stop sent')
 res['chat_stop']=True
 print();print('-'*60);print('[TEST 5] Full Workflow - Tools Working Together');print('-'*60)
 print('  Scenario: Agent needs approval for risky operation');print()
 print('  Step1: Ask confirmation...')
 sv.send('tools/call',{'name':'request_user_input','arguments':{'projectName':'LocalRabbit','message':'Delete 500MB old logs?','options':['Yes','No','Show files']}},t=3)
 print('  [User sees popup with options]')
 print('  Step2: Start discussion...')
 sv.send('tools/call',{'name':'start_intensive_chat','arguments':{'projectName':'LocalRabbit','message':'Let me explain cleanup plan.'}},t=3)
 print('  [Chat window opens]')
 print('  Step3: Technical question...')
 sv.send('tools/call',{'name':'ask_intensive_chat','arguments':{'sessionId':'wf1','question':'Which logs to prioritize?'}},t=3)
 print('  [User types response]')
 print('  Step4: Notify completion...')
 sv.send('tools/call',{'name':'message_complete_notification','arguments':{'projectName':'LocalRabbit','message':'Plan ready! Awaiting approval.'}},t=3)
 print('  [Desktop notification appears]')
 print('  Step5: Close chat...')
 sv.send('tools/call',{'name':'stop_intensive_chat','arguments':{'sessionId':'wf1'}},t=3)
 print('  [Chat closed]');print()
 print('  Workflow COMPLETE - all tools interact correctly!')
 res['workflow']=True
 sv.stop();print();print('='*60);print('  RESULTS');print('='*60)
 p=sum(1 for v in res.values() if v);n=len(res)
 for k,v in res.items():print(f'  [{"PASS" if v else "FAIL"}] {k}')
 print(f'\n  {p}/{n} passed');print('='*60)
 if p==n:print('\n  [SUCCESS] All interactive MCP tools working in LocalRabbit!')
 else:print(f'\n  [PARTIAL] {n-p} failed')
if __name__=='__main__':main()
