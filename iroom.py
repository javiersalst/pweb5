#!/usr/bin/python
# -*- coding: utf-8 -*- 

from flask import Flask, url_for, session, render_template, Response, request, flash, redirect, abort, jsonify
from flaskext.mysql import MySQL
import json
import time
import random
import string


mysql = MySQL()

app = Flask(__name__)
app.config.from_object(__name__)
app.config.from_envvar('IROOM_SETTINGS', silent=True)
mysql.init_app(app)
app.secret_key = 'clave-secreta-iroom'
app.config['USERNAME'] = 'adminroom'
app.config['PASSWORD'] = 'admin'
app.config['MYSQL_DATABASE_HOST'] = 'localhost'
app.config['MYSQL_DATABASE_USER'] = 'adroom'
app.config['MYSQL_DATABASE_PASSWORD'] = 'adminroom'
app.config['MYSQL_DATABASE_DB'] = 'iroom'
SENSORES = [
	('temperature', 'temperatura', 0),
	('humidity', 'humedad', 1),
	('light', 'luz', 2),
	('sound', 'sonido', 3),
	('motion', 'movimiento', 4),
]
NOMBRES = {
	'temperature': 'Temperatura',
	'humidity': 'Humedad',
	'light': 'Nivel de luz',
	'sound': 'Nivel de sonido',
	'motion': 'Movimiento',
}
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


# MEJORA 1: evolucion historica de un sensor
@app.route('/historico')
def historico():
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	sensor = request.args.get('sensor', 'temperature')
	if sensor not in NOMBRES:
		sensor = 'temperature'
	conn = mysql.connect()
	cursor = conn.cursor()
	try:
		cursor.execute ("SELECT time, valor FROM sensors WHERE nombre=%s ORDER BY time DESC LIMIT 30",(sensor,))
		filas = cursor.fetchall()
	finally:
		cursor.close()
		conn.close()
	filas = filas[::-1]
	horas = [fila[0].strftime('%H:%M:%S') for fila in filas]
	valores = [int(fila[1]) for fila in filas]
	return render_template('historico.html', sensor=sensor, nombres=NOMBRES, horas=horas, valores=valores)


# MEJORA 2: insertar URLs en el recortador desde la web
@app.route('/urls', methods=['GET', 'POST'])
def urls():
	if not session.get('logged_in'):
		return redirect(url_for('login'))
	conn = mysql.connect()
	cursor = conn.cursor()
	try:
		if request.method == 'POST':
			codigo = request.form['codigo'].strip()
			url = request.form['url'].strip()
			if codigo == '':
				codigo = ''.join(random.choice(string.ascii_letters + string.digits) for i in range(5))
			if not codigo.isalnum() or len(codigo) > 20:
				flash('El codigo solo puede tener letras y numeros (maximo 20)')
			elif not url.startswith('http://') and not url.startswith('https://'):
				flash('La URL tiene que empezar por http:// o https://')
			else:
				cursor.execute ("SELECT codigo FROM urls WHERE codigo=%s",(codigo,))
				if cursor.fetchone() is not None:
					flash('El codigo ' + codigo + ' ya existe')
				else:
					cursor.execute ("INSERT INTO urls(codigo, url) VALUES (%s, %s)",(codigo, url))
					conn.commit()
					flash('URL acortada: ' + request.host_url + 'URL/' + codigo)
			return redirect(url_for('urls'))
		cursor.execute ("SELECT codigo, url FROM urls ORDER BY codigo")
		lista = cursor.fetchall()
	finally:
		cursor.close()
		conn.close()
	return render_template('urls.html', lista=lista, servidor=request.host_url)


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
		
