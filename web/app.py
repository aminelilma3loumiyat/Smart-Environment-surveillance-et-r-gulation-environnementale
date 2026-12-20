import os, time
from functools import wraps
from flask import Flask, request, Response, render_template, redirect, url_for
import mysql.connector
app=Flask(__name__); app.secret_key=os.getenv('FLASK_SECRET_KEY','change-me')
def auth(f):
 @wraps(f)
 def wrapped(*a,**kw):
  x=request.authorization
  if not x or x.username!=os.getenv('WEB_USER') or x.password!=os.getenv('WEB_PASSWORD'):
   return Response('Authentification requise',401,{'WWW-Authenticate':'Basic realm="Smart Environment"'})
  return f(*a,**kw)
 return wrapped
def connect():
 return mysql.connector.connect(host='db',database=os.getenv('MYSQL_DATABASE'),user=os.getenv('MYSQL_USER'),password=os.getenv('MYSQL_PASSWORD'))
def query(sql,args=()):
 last_error=None
 for _ in range(10):
  try:
   c=connect(); cur=c.cursor(dictionary=True); cur.execute(sql,args); rows=cur.fetchall(); cur.close(); c.close(); return rows
  except mysql.connector.Error as e: last_error=e; time.sleep(2)
 raise last_error
@app.route('/')
@auth
def index():
 latest=query('SELECT m.*,s.ventilation,s.mode,s.online FROM measurements m LEFT JOIN room_states s ON s.room_id=m.room_id JOIN (SELECT room_id,MAX(id) id FROM measurements GROUP BY room_id) x ON x.id=m.id')
 events=query('SELECT * FROM events ORDER BY id DESC LIMIT 20')
 return render_template('index.html',latest=latest,events=events)
@app.route('/history/<room>')
@auth
def history(room):
 rows=query('SELECT * FROM measurements WHERE room_id=%s ORDER BY id DESC LIMIT 100',(room,)); return render_template('history.html',room=room,rows=rows)
@app.route('/command/<room>/<mode>',methods=['POST'])
@auth
def command(room,mode):
 if room not in {'AMPHI','BUREAU','LAB'} or mode not in {'on','off','auto'}: return 'Commande invalide',400
 import paho.mqtt.client as mqtt, json
 c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2); c.username_pw_set(os.getenv('MQTT_USER'),os.getenv('MQTT_PASSWORD'))
 try:
  c.connect('broker',1883,10); c.loop_start(); info=c.publish(f'rooms/{room}/commands',json.dumps({'mode':'auto' if mode=='auto' else 'manual','ventilation':mode=='on'}),qos=1); info.wait_for_publish(timeout=5); c.disconnect(); c.loop_stop()
 except Exception: return 'Broker indisponible',503
 return redirect(url_for('index'))
if __name__=='__main__': app.run(host='0.0.0.0',port=5000)
