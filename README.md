# Controle Financeiro — com login e CRUD

Sistema simples de controle de finanças pessoais, com cadastro, login e CRUD de receitas e despesas.

## O que ele faz

- **Cadastro e login** de usuário, com senha guardada com hash (nunca em texto claro)
- **Criar, editar e excluir** transações de receita e despesa
- **Listar** transações com **filtro por tipo** (receita/despesa) **e por categoria**
- **Mostrar o saldo total**, com receitas e despesas separadas
- **Validação** no formulário e no servidor, com mensagens de erro claras (ex.: valor precisa ser maior que zero, descrição obrigatória)

## Tecnologias

- **Front-end:** HTML, CSS e JavaScript puro (sem framework)
- **Back-end:** Python + Flask
- **Banco de dados:** SQLite (arquivo `financas.db`, criado sozinho na primeira execução)

> Aviso de segurança: não use em produção nem cadastre senhas reais neste sistema.

## Como rodar

Pré-requisito: Python 3.10 ou mais recente.

```bash
# 1. (recomendado) criar e ativar um ambiente virtual
python3 -m venv venv
source venv/bin/activate        # no Windows: venv\Scripts\activate

# 2. instalar as dependências
pip install -r requirements.txt

# 3. rodar o servidor
python app.py
```

Depois abra http://127.0.0.1:5000 no navegador, crie uma conta em **Criar conta** e entre.

Para parar o servidor, pressione `Ctrl+C` no terminal.

## Estrutura do projeto

```
controle-financeiro-crud/
├── app.py                  # Flask: rotas, login, API e regras de validação
├── requirements.txt        # Dependências (Flask)
├── .gitignore              # venv, __pycache__ e o banco de dados local
├── templates/
│   ├── login.html          # Página de login
│   ├── cadastro.html       # Página de cadastro
│   └── painel.html         # Painel: resumo, formulário e lista
└── static/
    ├── style.css           # Estilos
    └── app.js              # Busca os dados da API e monta a lista
```

## API (usada pelo JavaScript)

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/api/transacoes?tipo=&categoria=` | Lista as transações do usuário logado, com filtros |
| POST | `/api/transacoes` | Cria uma transação |
| PUT | `/api/transacoes/<id>` | Edita uma transação |
| DELETE | `/api/transacoes/<id>` | Exclui uma transação |
| GET | `/api/resumo` | Devolve receitas, despesas e saldo |

Exemplo de corpo para criar uma transação:

```json
{
  "tipo": "despesa",
  "descricao": "Supermercado",
  "categoria": "Alimentação",
  "valor": 150.75,
  "data": "2026-12-05"
}
```

Categorias disponíveis: Moradia, Alimentação, Transporte, Contas, Lazer, Saúde, Educação, Salário, Freelance e Outros.

## Como publicar no GitHub

```bash
git init
git add .
git commit -m "Controle financeiro: login e CRUD com Flask e SQLite"
git branch -M main
git remote add origin https://github.com/joao-master/controle-financeiro-crud.git
git push -u origin main
```

O banco de dados (`*.db`) e a pasta `venv/` já estão no `.gitignore` e não vão para o repositório.

## Próximos passos (ideias)

- Gráfico de gastos por categoria
- Exportar as transações para CSV
- Editar o perfil e trocar a senha
- Testes automatizados para a API
