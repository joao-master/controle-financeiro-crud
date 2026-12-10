"""
Controle Financeiro — login e CRUD com Flask e SQLite

Front-end: HTML, CSS e JavaScript puro.
Back-end: Python + Flask + SQLite (biblioteca padrão do Python).

Como rodar:
    pip install -r requirements.txt
    python app.py
Depois abra http://127.0.0.1:5000 no navegador.

Atenção: sistema para uso local.
Não use em produção e não cadastre senhas reais aqui.
"""

import os
import sqlite3
from datetime import date

from flask import (
    Flask, g, jsonify, redirect, render_template,
    request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
# Chave só para a sessão local. Em produção, use variável de ambiente.
app.secret_key = os.environ.get("SECRET_KEY", "chave-de-estudo-troque-em-producao")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "financas.db")

CATEGORIAS = [
    "Moradia", "Alimentação", "Transporte", "Contas", "Lazer",
    "Saúde", "Educação", "Salário", "Freelance", "Outros",
]


# ---------- Banco de dados ----------

def get_db():
    """Abre (ou reaproveita) a conexão com o SQLite da requisição."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def fechar_db(erro=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Cria as tabelas se ainda não existirem."""
    db = sqlite3.connect(DATABASE)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            senha_hash TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS transacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            tipo TEXT NOT NULL CHECK (tipo IN ('receita', 'despesa')),
            descricao TEXT NOT NULL,
            categoria TEXT NOT NULL,
            valor REAL NOT NULL CHECK (valor > 0),
            data TEXT NOT NULL,
            criado_em TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        );
        """
    )
    db.commit()
    db.close()


# Cria as tabelas ao carregar o app (necessário no servidor: lá o
# bloco __main__ não executa, então sem isto o banco nasceria vazio).
init_db()


# ---------- Autenticação ----------

def usuario_logado():
    """Devolve o usuário da sessão ou None."""
    usuario_id = session.get("usuario_id")
    if not usuario_id:
        return None
    db = get_db()
    return db.execute(
        "SELECT id, nome, email FROM usuarios WHERE id = ?", (usuario_id,)
    ).fetchone()


def exige_login():
    """Atalho: se não há login, redireciona para a página de login."""
    if not usuario_logado():
        return redirect(url_for("login"))
    return None


# ---------- Páginas ----------

@app.route("/")
def index():
    if usuario_logado():
        return redirect(url_for("painel"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    erro = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        if not email or not senha:
            erro = "Informe o e-mail e a senha."
        else:
            db = get_db()
            usuario = db.execute(
                "SELECT * FROM usuarios WHERE email = ?", (email,)
            ).fetchone()
            if usuario and check_password_hash(usuario["senha_hash"], senha):
                session["usuario_id"] = usuario["id"]
                return redirect(url_for("painel"))
            erro = "E-mail ou senha incorretos."
    return render_template("login.html", erro=erro)


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    erro = None
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        if not nome or not email or not senha:
            erro = "Preencha nome, e-mail e senha."
        elif "@" not in email or "." not in email:
            erro = "Informe um e-mail válido."
        elif len(senha) < 6:
            erro = "A senha precisa ter pelo menos 6 caracteres."
        else:
            db = get_db()
            existe = db.execute(
                "SELECT id FROM usuarios WHERE email = ?", (email,)
            ).fetchone()
            if existe:
                erro = "Já existe uma conta com esse e-mail."
            else:
                db.execute(
                    "INSERT INTO usuarios (nome, email, senha_hash) VALUES (?, ?, ?)",
                    (nome, email, generate_password_hash(senha)),
                )
                db.commit()
                return redirect(url_for("login"))
    return render_template("cadastro.html", erro=erro)


@app.route("/painel")
def painel():
    redirecionar = exige_login()
    if redirecionar:
        return redirecionar
    usuario = usuario_logado()
    return render_template(
        "painel.html", nome=usuario["nome"], categorias=CATEGORIAS,
        hoje=date.today().isoformat(),
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- API (usada pelo JavaScript do painel) ----------

def validar_transacao(dados):
    """Valida os dados de uma transação. Devolve (erros, dados_limpos)."""
    erros = []
    tipo = str(dados.get("tipo", "")).strip()
    descricao = str(dados.get("descricao", "")).strip()
    categoria = str(dados.get("categoria", "")).strip()
    data = str(dados.get("data", "")).strip()
    try:
        valor = float(dados.get("valor", 0))
    except (TypeError, ValueError):
        valor = 0

    if tipo not in ("receita", "despesa"):
        erros.append("Tipo precisa ser 'receita' ou 'despesa'.")
    if not descricao:
        erros.append("Informe a descrição.")
    if len(descricao) > 120:
        erros.append("A descrição pode ter no máximo 120 caracteres.")
    if categoria not in CATEGORIAS:
        erros.append("Escolha uma categoria válida.")
    if valor <= 0:
        erros.append("O valor precisa ser maior que zero.")
    if not data:
        erros.append("Informe a data.")
    return erros, {
        "tipo": tipo, "descricao": descricao, "categoria": categoria,
        "valor": valor, "data": data,
    }


def transacao_para_dict(linha):
    return {
        "id": linha["id"], "tipo": linha["tipo"],
        "descricao": linha["descricao"], "categoria": linha["categoria"],
        "valor": linha["valor"], "data": linha["data"],
    }


@app.route("/api/transacoes", methods=["GET"])
def listar_transacoes():
    usuario = usuario_logado()
    if not usuario:
        return jsonify({"erro": "Faça login para continuar."}), 401
    tipo = request.args.get("tipo", "").strip()
    categoria = request.args.get("categoria", "").strip()

    sql = "SELECT * FROM transacoes WHERE usuario_id = ?"
    params = [usuario["id"]]
    if tipo in ("receita", "despesa"):
        sql += " AND tipo = ?"
        params.append(tipo)
    if categoria:
        sql += " AND categoria = ?"
        params.append(categoria)
    sql += " ORDER BY data DESC, id DESC"

    db = get_db()
    linhas = db.execute(sql, params).fetchall()
    return jsonify([transacao_para_dict(l) for l in linhas])


@app.route("/api/transacoes", methods=["POST"])
def criar_transacao():
    usuario = usuario_logado()
    if not usuario:
        return jsonify({"erro": "Faça login para continuar."}), 401
    erros, dados = validar_transacao(request.get_json(silent=True) or {})
    if erros:
        return jsonify({"erro": " ".join(erros)}), 400
    db = get_db()
    cursor = db.execute(
        """INSERT INTO transacoes
           (usuario_id, tipo, descricao, categoria, valor, data)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (usuario["id"], dados["tipo"], dados["descricao"],
         dados["categoria"], dados["valor"], dados["data"]),
    )
    db.commit()
    linha = db.execute(
        "SELECT * FROM transacoes WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return jsonify(transacao_para_dict(linha)), 201


@app.route("/api/transacoes/<int:transacao_id>", methods=["PUT"])
def editar_transacao(transacao_id):
    usuario = usuario_logado()
    if not usuario:
        return jsonify({"erro": "Faça login para continuar."}), 401
    erros, dados = validar_transacao(request.get_json(silent=True) or {})
    if erros:
        return jsonify({"erro": " ".join(erros)}), 400
    db = get_db()
    cursor = db.execute(
        """UPDATE transacoes SET tipo = ?, descricao = ?, categoria = ?,
           valor = ?, data = ? WHERE id = ? AND usuario_id = ?""",
        (dados["tipo"], dados["descricao"], dados["categoria"],
         dados["valor"], dados["data"], transacao_id, usuario["id"]),
    )
    db.commit()
    if cursor.rowcount == 0:
        return jsonify({"erro": "Transação não encontrada."}), 404
    linha = db.execute(
        "SELECT * FROM transacoes WHERE id = ?", (transacao_id,)
    ).fetchone()
    return jsonify(transacao_para_dict(linha))


@app.route("/api/transacoes/<int:transacao_id>", methods=["DELETE"])
def excluir_transacao(transacao_id):
    usuario = usuario_logado()
    if not usuario:
        return jsonify({"erro": "Faça login para continuar."}), 401
    db = get_db()
    cursor = db.execute(
        "DELETE FROM transacoes WHERE id = ? AND usuario_id = ?",
        (transacao_id, usuario["id"]),
    )
    db.commit()
    if cursor.rowcount == 0:
        return jsonify({"erro": "Transação não encontrada."}), 404
    return jsonify({"ok": True})


@app.route("/api/resumo", methods=["GET"])
def resumo():
    usuario = usuario_logado()
    if not usuario:
        return jsonify({"erro": "Faça login para continuar."}), 401
    db = get_db()
    linhas = db.execute(
        """SELECT tipo, COALESCE(SUM(valor), 0) AS total
           FROM transacoes WHERE usuario_id = ? GROUP BY tipo""",
        (usuario["id"],),
    ).fetchall()
    totais = {linha["tipo"]: linha["total"] for linha in linhas}
    receitas = totais.get("receita", 0)
    despesas = totais.get("despesa", 0)
    return jsonify({
        "receitas": receitas,
        "despesas": despesas,
        "saldo": receitas - despesas,
    })


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
