#!/usr/bin/python
# -*- coding: utf-8 -*- 

from flask import Flask, url_for, session, render_template, Response, request, flash, redirect, abort, jsonify
from flaskext.mysql import MySQL
import json
import time


mysql = MySQL()

app = Flask(__name__)
app.config.from_object(__name__)
app.config.from_envvar('IROOM_SETTINGS', silent=True)
mysql.init_app(app)
SENSORES = [
	('temperature', 'temperatura', 0),
	('humidity', 'humedad', 1),
	('light', 'luz', 2),
	('sound', 'sonido', 3),
	('motion', 'movimiento', 4),
]
def event_sensor():
	last_value = [-1,-1,-1,-1,-1]
	while True:		   
		conn = mysql.connect()
		cursor = conn.cursor()
		try:
			for nombre_db, tipo_json, idx in SENSORES:
				cursor.execute ("SELECT valor FROM sensors WHERE nombre=%s ORDER BY time DESC LIMIT 1",(nombre_db,))
				fila = cursor.fetchone()
				if fila is not None:
					valor = int(fila[0])
					if valor != last_value[idx]:
						payload = {"tipo":tipo_json, "valor": valor}
						data_json = json.dumps(payload)
						print(payload)
						yield f"data: {data_json}\n\n"
						last_value[idx] = valor
		finally:
			cursor.close()
			conn.close()
		time.sleep(1)
			#flash('Actualizado sensor de temperatura')
			 
		
	   
@app.route('/update_sensor')
def sse_request():	  
	return Response(event_sensor(), mimetype='text/event-stream')
	  
@app.route('/')
def main(): 
	return render_template('index.html')
		
@app.route('/sensors')
def sensors():
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	return render_template('sensors.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
	error = None
	if request.method == 'POST':
		if request.form['username'] != app.config['USERNAME']:
			error = 'Invalid username'
		elif request.form['password'] != app.config['PASSWORD']:
			error = 'Invalid password'
		else:
			session['logged_in'] = True
			flash('Has entrado en la sesion')
			return redirect(url_for('sensors'))
	return render_template('login.html', error=error)


@app.route('/logout')
def logout():
	session.pop('logged_in', None)
	flash('Has salido de la sesion')
	return redirect(url_for('main'))


@app.route('/URL/<codigo>')
def acortador(codigo):
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	conn = mysql.connect()
	cursor = conn.cursor()
	try:
		cursor.execute ("SELECT url FROM urls WHERE codigo=%s LIMIT 1",(codigo,))
		fila = cursor.fetchone()
	finally:
		cursor.close()
		conn.close()
	if fila is not None:
		return redirect(fila[0], code=302)
	return redirect(url_for('main'))


@app.route('/iluminacion')
def iluminacion():
	return render_template('iluminacion.html')
	

@app.route('/setcolor', methods=['GET'])
def setcolor():
	color = request.args.get('color')
	red = int('0x' + color[1:3], 16)
	green = int('0x' + color[3:5], 16)
	blue = int('0x' + color[5:7], 16)
	conn = mysql.connect()
	cursor = conn.cursor()
	try:
		cursor.execute ("INSERT INTO sensors(nombre, valor) VALUES (%s, %s)",('red', red))
		cursor.execute ("INSERT INTO sensors(nombre, valor) VALUES (%s, %s)",('green', green))
		cursor.execute ("INSERT INTO sensors(nombre, valor) VALUES (%s, %s)",('blue', blue))
		conn.commit()
		print("red:" + str(red) + " green:" + str(green) + " blue:" + str(blue))
	finally:
		cursor.close()
		conn.close()
	return jsonify(color=color)


if __name__=='__main__':
	with app.test_request_context():
		app.debug = True
		app.run(host ='0.0.0.0')
		
