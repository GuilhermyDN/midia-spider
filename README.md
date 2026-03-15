# 🕷️ Mídia Spider — Gerador de Posts para Instagram com IA

Gera 2 posts por dia para o nicho **Tech / IA / Dev**, com legenda e hashtags criadas pelo Claude.
Você escolhe o melhor no painel e aprova com um clique.

---

## ⚡ Setup rápido (3 passos)

### 1. Obtenha sua Claude API Key
1. Acesse [console.anthropic.com](https://console.anthropic.com)
2. Crie uma conta e gere uma API key
3. Copie a chave

### 2. Configure o backend
```bash
cd backend

# Crie o arquivo .env
cp ../.env.example .env
# Abra .env e cole sua ANTHROPIC_API_KEY

# Instale dependências
pip install -r requirements.txt

# Inicie o servidor
python -m uvicorn main:app --reload --port 8000
```

### 3. Configure o frontend
```bash
cd frontend

# Instale dependências
npm install

# Inicie o painel
npm start
```

Acesse o painel em: **http://localhost:3000**

---

## 🎯 Como usar

### Geração automática
- Todo dia às **08:00** (Horário de Brasília), o sistema coleta notícias e gera 2 posts
- Acesse o painel e eles aparecem na aba **"Para Aprovar"**

### Geração manual
- No painel, clique em **"⚡ Gerar agora"** para gerar os posts na hora

### Aprovar um post
1. Leia o preview no estilo Instagram
2. Edite a legenda ou hashtags se quiser
3. Clique **✅ Aprovar** no melhor dos 2
4. Rejeite o outro com **❌ Rejeitar**
5. Copie o conteúdo com **📋 Copiar tudo** e publique no Instagram

---

## 📁 Estrutura do projeto

```
midia-spider/
├── backend/
│   ├── main.py          # API FastAPI (endpoints)
│   ├── database.py      # Modelos SQLite
│   ├── collector.py     # Coleta RSS feeds tech/IA
│   ├── generator.py     # Geração com Claude API
│   ├── scheduler.py     # Job diário automático
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.jsx          # Painel principal
│       └── components/
│           └── PostCard.jsx # Card de cada post
└── .env.example
```

---

## 🔧 Personalização

**Adicionar/remover feeds RSS:** edite `backend/collector.py` → array `RSS_FEEDS`

**Mudar palavras-chave do nicho:** edite `backend/collector.py` → array `KEYWORDS_NICHO`

**Mudar horário de geração:** edite `.env` → `SCHEDULE_HOUR` e `SCHEDULE_MINUTE`

**Mudar o tom dos posts:** edite `backend/generator.py` → array `TONS`

---

## 🗺️ Roadmap

- [x] MVP: coleta + geração + aprovação
- [ ] Geração de imagem com IA (Ideogram, DALL-E)
- [ ] Publicação automática via Instagram API
- [ ] Múltiplas contas
- [ ] Análise de performance dos posts publicados
