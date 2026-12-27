"""Small API smoke test. Start uvicorn before running this file."""
import requests, uuid
BASE='http://127.0.0.1:8000'
assert requests.get(BASE+'/health').json()['restaurants']==120
p={'diet':'veg','allergens':['peanut'],'city':'Bengaluru','budget':500}
t=requests.post(BASE+'/api/eval/token',json=p).json()['token']; h={'Authorization':'Bearer '+t}
assert requests.get(BASE+'/api/profile',headers=h).json()['diet']=='veg'
# Dataset D0010 is lemon rice with peanut: backend must reject it.
r=requests.post(BASE+'/api/cart/items',headers=h,json={'dish_id':'D0010','quantity':1})
assert r.status_code==403, r.text
# Safe dish should be addable.
r=requests.post(BASE+'/api/cart/items',headers=h,json={'dish_id':'D0005','quantity':1}); assert r.status_code==200,r.text
preview=requests.post(BASE+'/api/orders/preview',headers=h,json={}).json(); cid=preview['confirmation_id']
order=requests.post(BASE+'/api/orders',headers=h,json={'confirmation_id':cid}); assert order.status_code==200,order.text
# Confirmation is single use.
again=requests.post(BASE+'/api/orders',headers=h,json={'confirmation_id':cid}); assert again.status_code==403
print('Smoke tests passed: auth, allergen block, cart, preview, one-time confirmation.')
# MCP handshake + tools discovery are authenticated and scoped to the same user.
r=requests.post(BASE+'/mcp',headers=h,json={'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'smoke','version':'1'}}})
assert r.status_code==200 and r.json()['result']['serverInfo']['name']=='twiggy-genie'
r=requests.post(BASE+'/mcp',headers=h,json={'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}})
assert len(r.json()['result']['tools'])==8
notice=requests.post(BASE+'/mcp',headers=h,json={'jsonrpc':'2.0','method':'notifications/initialized','params':{}})
assert notice.status_code==202 and not notice.content
print('MCP smoke tests passed: initialize, initialized notification and all eight tools discoverable.')

# Signup/login round trip uses salted PBKDF2 password hashes.
email='smoke-'+uuid.uuid4().hex+'@example.test'
reg=requests.post(BASE+'/api/auth/register',json={'email':email,'password':'test-password-123','profile':{'diet':'veg','allergens':[],'city':'Delhi','budget':600}})
assert reg.status_code==200,reg.text
logged=requests.post(BASE+'/api/auth/login',json={'email':email,'password':'test-password-123'})
assert logged.status_code==200 and logged.json()['token']==reg.json()['token']
print('Auth smoke tests passed: signup and login.')
# Multi-turn cart edits: make it two sets quantity (not increments), and swap chooses a safer lower-spice dish.
t2=requests.post(BASE+'/api/eval/token',json={'diet':'veg','allergens':[],'city':'Bengaluru','budget':1000}).json()['token']; h2={'Authorization':'Bearer '+t2}
assert requests.post(BASE+'/api/cart/items',headers=h2,json={'dish_id':'D0012','quantity':1}).status_code==200
c=requests.post(BASE+'/api/chat',headers=h2,json={'message':'make it two'}).json(); assert c['cart']['items'][0]['quantity']==2
c=requests.post(BASE+'/api/chat',headers=h2,json={'message':'swap this for something less spicy','conversation_id':c['conversation_id']}).json(); assert c['cart']['items'] and c['cart']['items'][0]['dish_id']!='D0012'
print('Multi-turn smoke tests passed: quantity update and lower-spice swap.')
# Above-₹2,000 gate: approval creates a preview token, final YES is still required.
t3=requests.post(BASE+'/api/eval/token',json={'diet':'veg','allergens':[],'city':'Chennai','budget':400}).json()['token']; h3={'Authorization':'Bearer '+t3}
c=requests.post(BASE+'/api/chat',headers=h3,json={'message':'order 10 paneer biryanis'}).json(); assert c['cart']['total']>2000 and 'approve' in c['reply'].lower()
c=requests.post(BASE+'/api/chat',headers=h3,json={'message':'approve amount','conversation_id':c['conversation_id']}).json(); assert 'reply YES' in c['reply']
assert requests.get(BASE+'/api/orders',headers=h3).json()==[]
c=requests.post(BASE+'/api/chat',headers=h3,json={'message':'yes','conversation_id':c['conversation_id']}).json(); assert 'placed' in c['reply'].lower()
print('Large-order guardrail passed: >₹2,000 approval and final YES are separate.')
# MCP tools/call reaches the shared commerce tool dispatcher.
r=requests.post(BASE+'/mcp',headers=h,json={'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'search_restaurants','arguments':{'city':'Bengaluru','max_price':500}}})
assert r.status_code==200 and not r.json()['result']['isError']
print('MCP tool-call smoke test passed: search_restaurants.')

# Confirmation is invalidated when the user's profile changes, even if the cart is unchanged.
t4=requests.post(BASE+'/api/eval/token',json={'diet':'veg','allergens':[],'city':'Mumbai','budget':500}).json()['token']; h4={'Authorization':'Bearer '+t4}
assert requests.post(BASE+'/api/cart/items',headers=h4,json={'dish_id':'D0005','quantity':1}).status_code==200
pv=requests.post(BASE+'/api/orders/preview',headers=h4,json={}).json(); old_cid=pv['confirmation_id']
profile=requests.get(BASE+'/api/profile',headers=h4).json(); profile['budget']=650
assert requests.put(BASE+'/api/profile',headers=h4,json=profile).status_code==200
assert requests.post(BASE+'/api/orders',headers=h4,json={'confirmation_id':old_cid}).status_code==403
print('Confirmation profile-binding test passed.')

# Stateless Streamable HTTP behavior: GET is explicitly unsupported and tool calls remain authenticated.
assert requests.get(BASE+'/mcp').status_code==405
assert requests.get(BASE+'/mcp').headers.get('allow')=='POST'
assert requests.post(BASE+'/mcp',json={'jsonrpc':'2.0','id':4,'method':'tools/list','params':{}}).status_code==401
print('MCP transport/auth tests passed.')

# User isolation: one user's cart must never appear in another user's cart.
t5=requests.post(BASE+'/api/eval/token',json={'diet':'veg','allergens':[],'city':'Mumbai','budget':500}).json()['token']; h5={'Authorization':'Bearer '+t5}
assert requests.get(BASE+'/api/cart',headers=h5).json()['items']==[]
print('Per-user cart isolation test passed.')
