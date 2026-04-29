# -*- coding: utf-8 -*-
from msilib.text import tables
from xmlrpc.client import _datetime
from flask import Flask, jsonify, render_template, request, redirect, url_for
import cx_Oracle
from datetime import datetime

app = Flask(__name__)

app.jinja_env.lstrip_blocks = True;
app.jinja_env.trim_blocks = True;


#povezivanje sa bazom
def get_oracle_connection():
    dsn_tns = cx_Oracle.makedsn('localhost', '1521', service_name='ORCL')
    connection = cx_Oracle.connect(user='c##registracija', password='c##registracija', dsn=dsn_tns)
    return connection

#pocetna
@app.route('/')
def index():
    tables = ["Vlasnik", "TehnickiPregled", "Ovlascenik", "Vozilo", "PolisaOsiguranja", "RegistracioniList", "OcitanaSD", "Uplatnica", "StavkaUplatnice", "Ovlascenje"]
    table_data = {}

    connection = get_oracle_connection()
    cursor = connection.cursor()

    for table in tables:
        try:
            if table.lower() == "vozilo":
                query = """
                    SELECT registracioni_broj, god_proizvodnje, masa, zapremina, marka, 
                           VrstaTip.getVrsta(vrsta) AS vrsta, boja, snaga, namena, broj_motora, 
                           nosivost, tip_model, vrsta_goriva, jmbg_vlas
                    FROM Vozilo
                """
            else:
                query = f"SELECT * FROM {table}"

            cursor.execute(query)
            columns = [col[0] for col in cursor.description]
            result = cursor.fetchall()
            table_data[table] = {'columns': columns, 'rows': result}
        except cx_Oracle.DatabaseError as e:
            table_data[table] = {'error': str(e)}

    cursor.close()
    connection.close()

    return render_template('index.html', tables=tables, table_data=table_data)

#CRUD operacije za sve tabele(genericke)
@app.route('/StavkaUplatnice/add', methods=['POST', 'GET'])
def add_stavkauplatnice():
    if request.method == 'GET':
        connection = get_oracle_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT column_name FROM user_tab_columns WHERE table_name = 'STAVKAUPLATNICE'")
        columns = [row[0] for row in cursor.fetchall()]
        cursor.close()
        connection.close()
        return render_template('add_record.html', table_name='StavkaUplatnice', columns=columns)

    data = request.form.to_dict()
    connection = get_oracle_connection()
    cursor = connection.cursor()

    try:
        insert_data = {}
        for key, value in data.items():
            if 'datum' in key.lower() or 'vazi_do' in key.lower():
                if value:
                    insert_data[key] = f"DATE '{value}'"
                else:
                    insert_data[key] = 'NULL'
            else:
                insert_data[key] = f"'{value}'"

        columns_str = ', '.join(insert_data.keys())
        values_str = ', '.join(insert_data.values())

        insert_query = f"INSERT INTO StavkaUplatnice ({columns_str}) VALUES ({values_str})"
        cursor.execute(insert_query)
        connection.commit()

    except cx_Oracle.DatabaseError as e:
        return f"Došlo je do greške prilikom dodavanja stavke: {str(e)}", 500
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('index', table_name='StavkaUplatnice', _anchor=f"table-StavkaUplatnice"))


@app.route('/<table_name>/add', methods=['POST', 'GET'])
def add_record(table_name):
    if request.method == 'GET':
        connection = get_oracle_connection()
        cursor = connection.cursor()

        if table_name.lower() == 'vozilo':
            columns = [
            "registracioni_broj", "god_proizvodnje", "masa", "zapremina", "marka",
            "vrsta", "boja", "snaga", "namena", "broj_motora", 
            "nosivost", "tip_model", "vrsta_goriva", "jmbg_vlas"]
        else:
            cursor.execute(f"SELECT column_name FROM user_tab_columns WHERE table_name = '{table_name.upper()}'")
            columns = [row[0] for row in cursor.fetchall()]
        cursor.close()
        connection.close()
        return render_template('add_record.html', table_name=table_name, columns=columns)

    data = request.form.to_dict()
    connection = get_oracle_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(f"SELECT column_name FROM user_tab_columns WHERE table_name = '{table_name.upper()}'")
        columns = [row[0] for row in cursor.fetchall()]

        insert_data = {}
        for key, value in data.items():
            if 'datum' in key.lower() or 'vazi_do' in key.lower():
                if value:
                    insert_data[key] = f"DATE '{value}'"
                else:
                    insert_data[key] = 'NULL'
            elif key.lower() == 'vrsta':
                insert_data[key] = f"VrstaTip('{value}')"
            else:
                insert_data[key] = f"'{value}'"

        columns_str = ', '.join(insert_data.keys())
        values_str = ', '.join(insert_data.values())

        insert_query = f"INSERT INTO {table_name} ({columns_str}) VALUES ({values_str})"
        cursor.execute(insert_query)
        connection.commit()

    except cx_Oracle.DatabaseError as e:
        return f"Došlo je do greške prilikom dodavanja zapisa: {str(e)}", 500
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('index', table_name=table_name, _anchor=f"table-{table_name}"))


@app.route('/StavkaUplatnice/update/<id_stavke>/<id_uplatnice>', methods=['POST', 'GET'])
def update_stavkauplatnice(id_stavke, id_uplatnice):
    if request.method == 'GET':
        connection = get_oracle_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("SELECT column_name FROM user_tab_columns WHERE table_name = 'STAVKAUPLATNICE'")
            columns = [row[0] for row in cursor.fetchall()]

            query = """
                SELECT * FROM stavkauplatnice
                WHERE id_stavke = :id_stavke AND id_uplatnice = :id_uplatnice
            """
            cursor.execute(query, {"id_stavke": id_stavke, "id_uplatnice": id_uplatnice})
            record = cursor.fetchone()

            if not record:
                return f"Zapis sa ključem '{id_stavke}', '{id_uplatnice}' ne postoji u tabeli 'stavkauplatnice'.", 404

            columns = [col[0] for col in cursor.description]
            return render_template('update_record.html', table_name='StavkaUplatnice', columns=columns, record=record, enumerate=enumerate)

        finally:
            cursor.close()
            connection.close()

    data = request.form.to_dict()
    connection = get_oracle_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT column_name FROM user_tab_columns WHERE table_name = 'STAVKAUPLATNICE'")
        columns = [row[0] for row in cursor.fetchall()]

        select_query = """
            SELECT * FROM stavkauplatnice
            WHERE id_stavke = :id_stavke AND id_uplatnice = :id_uplatnice
        """
        cursor.execute(select_query, {"id_stavke": id_stavke, "id_uplatnice": id_uplatnice})
        current_record = cursor.fetchone()

        if not current_record:
            return f"Zapis sa ključem '{id_stavke}', '{id_uplatnice}' ne postoji za ažuriranje.", 404

        current_data = dict(zip(columns, current_record))
        updated_fields = {}
        params = {}

        for key, value in data.items():
            current_value = current_data.get(key)

            if 'datum' in key.lower() or 'vazi_do' in key.lower():
                if value:
                    updated_fields[key] = f"{key} = DATE '{value}'"
                else:
                    updated_fields[key] = f"{key} = NULL"
            
            else:
                if str(current_value) != value:
                    updated_fields[key] = f"{key} = :{key}"
                    params[key] = value

        if not updated_fields:
            return "Nema promenjenih vrednosti za ažuriranje.", 400

        updates = ', '.join(updated_fields.values())
        update_query = f"UPDATE stavkauplatnice SET {updates} WHERE id_stavke = :id_stavke AND id_uplatnice = :id_uplatnice"
        params["id_stavke"] = id_stavke
        params["id_uplatnice"] = id_uplatnice

        cursor.execute(update_query, params)
        connection.commit()

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('index', table_name='StavkaUplatnice', _anchor=f"table-StavkaUplatnice"))


@app.route('/<table_name>/update/<record_id>', methods=['POST', 'GET'])
def update_record(table_name, record_id):
    if request.method == 'GET':
        connection = get_oracle_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(f"SELECT column_name FROM user_tab_columns WHERE table_name = '{table_name.upper()}'")
            columns = [row[0] for row in cursor.fetchall()]

            if table_name.lower() == 'vozilo':
                query = """
                    SELECT registracioni_broj, god_proizvodnje, masa, zapremina, marka, 
                           VrstaTip.getVrsta(vrsta) AS vrsta, boja, snaga, namena, broj_motora, 
                           nosivost, tip_model, vrsta_goriva, jmbg_vlas
                    FROM Vozilo
                    WHERE registracioni_broj = :record_id
                """
                cursor.execute(query, {"record_id": record_id})
                record = cursor.fetchone()
                columns = [
                    "registracioni_broj", "god_proizvodnje", "masa", "zapremina", "marka",
                    "vrsta", "boja", "snaga", "namena", "broj_motora", 
                    "nosivost", "tip_model", "vrsta_goriva", "jmbg_vlas"
                ]
            else:
                query = f"SELECT * FROM {table_name} WHERE {columns[0]} = :record_id"
                cursor.execute(query, {"record_id": record_id})
                record = cursor.fetchone()

            if not record:
                return f"Zapis sa ključem '{record_id}' ne postoji u tabeli '{table_name}'.", 404

            return render_template('update_record.html', table_name=table_name, columns=columns, record=record, enumerate=enumerate)

        finally:
            cursor.close()
            connection.close()

    data = request.form.to_dict()
    connection = get_oracle_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(f"SELECT column_name FROM user_tab_columns WHERE table_name = '{table_name.upper()}'")
        columns = [row[0] for row in cursor.fetchall()]
        primary_key = 'registracioni_broj' if table_name.lower() == 'vozilo' else columns[0]

        select_query = f"SELECT * FROM {table_name} WHERE {primary_key} = :record_id"
        cursor.execute(select_query, {"record_id": record_id})

        current_record = cursor.fetchone()

        if not current_record:
            return f"Zapis sa ključem '{record_id}' ne postoji za ažuriranje.", 404

        current_data = dict(zip(columns, current_record))
        updated_fields = {}
        params = {}

        for key, value in data.items():
            current_value = current_data.get(key)

            if 'datum' in key.lower() or 'vazi_do' in key.lower():
                if value:
                    updated_fields[key] = f"{key} = DATE '{value}'"
                else:
                    updated_fields[key] = f"{key} = NULL"
            
            elif key.lower() == 'vrsta':
                if current_value != value:
                    updated_fields[key] = f"{key} = VrstaTip('{value}')"
            
            else:
                if str(current_value) != value:
                    updated_fields[key] = f"{key} = :{key}"
                    params[key] = value

        if not updated_fields:
            return "Nema promenjenih vrednosti za ažuriranje.", 400

        updates = ', '.join(updated_fields.values())
        update_query = f"UPDATE {table_name} SET {updates} WHERE {primary_key} = :record_id"
        params["record_id"] = record_id

        print("Generated query:", update_query)
        print("Parameters:", params)

        cursor.execute(update_query, params)
        connection.commit()

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('index', table_name=table_name, _anchor=f"table-{table_name}"))


@app.route('/StavkaUplatnice/delete/<id_stavke>/<id_uplatnice>')
def delete_stavkauplatnice(id_stavke, id_uplatnice):
    connection = get_oracle_connection()
    cursor = connection.cursor()

    try:
        delete_query = """
            DELETE FROM StavkaUplatnice
            WHERE id_stavke = :id_stavke AND id_uplatnice = :id_uplatnice
        """
        cursor.execute(delete_query, {"id_stavke": id_stavke, "id_uplatnice": id_uplatnice})
        connection.commit()

    except cx_Oracle.DatabaseError as e:
        return f"Došlo je do greške prilikom brisanja stavke: {str(e)}", 500
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('index', table_name='StavkaUplatnice', _anchor=f"table-StavkaUplatnice"))


@app.route('/<table_name>/delete/<record_id>')
def delete_record(table_name, record_id):
    connection = get_oracle_connection()
    cursor = connection.cursor()
    cursor.execute(f"SELECT column_name FROM user_tab_columns WHERE table_name = '{table_name.upper()}' AND column_id = 1")
    primary_key = cursor.fetchone()[0]
    cursor.execute(f"DELETE FROM {table_name} WHERE {primary_key} = :1", (record_id,))
    connection.commit()
    cursor.close()
    connection.close()
    return redirect(url_for('index', table_name=table_name, _anchor=f"table-{table_name}"))

#procedure i funkcije
@app.route('/azuriraj_vazeci_status', methods=['POST'])
def azuriraj_vazeci_status():
    connection = get_oracle_connection()
    cursor = connection.cursor()
    
    try:
        cursor.callproc("azuriraj_vazeci_status")
        connection.commit()
    except cx_Oracle.DatabaseError as e:
        return jsonify({"error": str(e)}), 500
    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('index', _anchor=f"table-RegistracioniList"))

@app.route('/Uplatnica/izracunaj_ukupan_iznos/<int:id_uplatnice>')
def izracunaj_ukupan_iznos(id_uplatnice):
    connection = get_oracle_connection()
    cursor = connection.cursor()
    
    try:
        cursor.callproc("izracunaj_ukupan_iznos", [id_uplatnice])
        connection.commit()
    except cx_Oracle.DatabaseError as e:
        print(f"Greška prilikom izračunavanja iznosa: {e}")
    finally:
        cursor.close()
        connection.close()
    
    return redirect(url_for('index', _anchor=f"table-Uplatnica"))

@app.route('/Vozilo/izracunaj_porez/<registracioni_broj>')
def izracunaj_porez_vozilo(registracioni_broj):
    connection = get_oracle_connection()
    cursor = connection.cursor()
    try:
        query = """
            SELECT masa, zapremina, snaga 
            FROM Vozilo 
            WHERE registracioni_broj = :rb
        """
        cursor.execute(query, {"rb": registracioni_broj})
        row = cursor.fetchone()
        if row is None:
            message = f"Vozilo sa oznakom {registracioni_broj} nije pronađeno."
            return render_template('popup.html', message=message, redirect_url=url_for('index', _anchor=f"table-Vozilo"))
        
        masa, zapremina, snaga = row

        cursor.execute("""
            SELECT PorezTip(:masa, :zapremina, :snaga).izracunaj_porez() AS porez
            FROM dual
        """, {"masa": masa, "zapremina": zapremina, "snaga": snaga})
        porez_row = cursor.fetchone()
        if porez_row is None or porez_row[0] is None:
            message = "Došlo je do greške prilikom obračuna poreza."
        else:
            porez = porez_row[0]
            message = f"Iznos poreza za vozilo {registracioni_broj} je: {porez} din."

        return render_template('popup.html', message=message, redirect_url=url_for('index', _anchor=f"table-Vozilo"))
    except cx_Oracle.DatabaseError as e:
        return render_template('popup.html', message=str(e), redirect_url=url_for('index', _anchor=f"table-Vozilo"))
    finally:
        cursor.close()
        connection.close()


@app.route('/PolisaOsiguranja/izracunaj_konacni/<broj_polise>')
def izracunaj_konacni_iznos(broj_polise):
    connection = get_oracle_connection()
    cursor = connection.cursor()
    try:
        # Uzmi vrednosti iz baze
        query = """
            SELECT iznos, doplata_premije, popust_premije
            FROM PolisaOsiguranja
            WHERE broj_polise = :bp
        """
        cursor.execute(query, {"bp": broj_polise})
        row = cursor.fetchone()
        if row is None:
            return redirect(url_for('index', _anchor="table-PolisaOsiguranja"))

        osnovica, doplata, popust = row

        # Izračunaj pomoću tipa KonacniIznosTip
        cursor.execute("""
            SELECT KonacniIznosTip(:osnovica, :doplata, :popust).izracunaj_ukupno() AS ukupno
            FROM dual
        """, {"osnovica": osnovica, "doplata": doplata, "popust": popust})
        result_row = cursor.fetchone()

        if result_row and result_row[0] is not None:
            konacni = result_row[0]
            # Upisi odmah u tabelu
            cursor.execute("""
                UPDATE PolisaOsiguranja
                SET konacni_iznos = :konacni
                WHERE broj_polise = :bp
            """, {"konacni": konacni, "bp": broj_polise})
            connection.commit()

        return redirect(url_for('index', _anchor="table-PolisaOsiguranja"))

    except cx_Oracle.DatabaseError:
        return redirect(url_for('index', _anchor="table-PolisaOsiguranja"))
    finally:
        cursor.close()
        connection.close()



if __name__ == '__main__':
    app.run(debug=True)