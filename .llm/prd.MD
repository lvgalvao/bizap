## 1) Visão geral

### 1.1 Contexto
Você possui um banco transacional com registros de **grupos** e **mensagens** do WhatsApp. O objetivo é criar um sistema de análise (BI) para acompanhar:
- **Saúde do grupo** (inatividade por janelas: 1h, 3h, 6h, 1d)
- **Grupos mais ativos**
- **Membros mais engajados**
- **Volume de mensagens** (por hora/dia, por grupo, por membro)

### 1.2 Resultado esperado
Um painel Streamlit onde o gestor "bate o olho" e responde:
- **Quais grupos estão parados agora** (por faixas de tempo)
- **Quais grupos estão em alta/queda** (tendência semana vs semana anterior)
- **Quem são os membros mais ativos**
- **Como está o volume de mensagens** (gráfico horário dos últimos 7 dias)

---

## 2) Escopo

### 2.1 Implementado (MVP)
1. **Overview (página principal)**
   - Cards: total mensagens (período), total grupos, grupos em risco >3h, em risco >6h
   - Tabela "Grupos em Risco Agora" com badges de status coloridos e tendência
   - Gráfico de barras: volume por hora (últimos 7 dias, range completo com zeros)
   - Ranking top 10 grupos por volume
2. **Saúde dos Grupos**
   - Tabela de todos os grupos: última msg, tempo parado, msgs 24h/7d, badge de status, tendência %
   - Filtro por faixa de inatividade (multiselect: Ativo, >1h, >3h, >6h, >24h, Nunca)
3. **Engajamento por Membro**
   - Toggle 7d/30d
   - Ranking: membro (push_name), grupo, mensagens, dias ativos
   - Filtro por grupo via sidebar
4. **Detalhe do Grupo**
   - Cards: última msg (tempo parado), msgs 24h, msgs 7d, tendência 7d
   - Gráfico série temporal horária (7 dias)
   - Top membros do grupo
5. **Filtros globais (sidebar compartilhada)**
   - Período: 24 horas / 7 dias / 30 dias
   - Grupo: Todos + dropdown
   - Botão Atualizar (limpa cache)

### 2.2 Fora do escopo (por enquanto)
- NLP avançado (sentimento, tópicos, intenção)
- Moderação automática / detecção de spam
- Notificação WhatsApp/Telegram (Fase 2)
- Multi-tenant — assumir single-tenant
- Feed de últimas mensagens (amostra)
- Filtro por sender/push_name
- Filtro de período custom

---

## 3) Usuários e casos de uso

### 3.1 Persona principal
**Gestor de comunidade / suporte / operações**
Precisa identificar rapidamente:
- grupos parados
- grupos com queda de atividade
- membros "líderes"
- sinais de abandono

### 3.2 Casos de uso (MVP)
1. "Quais grupos não têm mensagens há mais de 3 horas agora?"
2. "Quais foram os 10 grupos com mais mensagens nas últimas 24 horas?"
3. "Quem são os 20 membros mais engajados nos últimos 7 dias?"
4. "Esse grupo X está saudável? (tendência de volume e última mensagem)"
5. "Quais grupos morreram nas últimas 2 semanas (queda forte / inatividade)?"

---

## 4) Fonte de dados

### 4.1 Esquema atual (Postgres via Supabase)

```sql
CREATE TABLE IF NOT EXISTS groups (
    id TEXT PRIMARY KEY,
    subject TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    remote_jid TEXT NOT NULL,
    group_id TEXT REFERENCES groups(id),
    sender TEXT,
    content TEXT,
    push_name TEXT,
    message_timestamp TIMESTAMP WITH TIME ZONE,
    status TEXT,
    read_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_group_id ON messages(group_id);
```

### 4.2 Acesso aos dados
- **Via REST API**: `supabase-py` (PostgREST), sem SQL direto
- Credenciais: `SUPABASE_URL` + `SUPABASE_KEY` no `.env`
- Todas as queries são feitas com `.table("messages").select(columns).gte("created_at", threshold)` + paginação
- Lógica de COALESCE e agregações feitas em Pandas no cliente

### 4.3 Observações importantes
* `message_timestamp` é o campo autoritativo para "quando a mensagem ocorreu"
* `created_at` é fallback (quando gravou no banco)
* `sender` identifica o membro; `push_name` é o nome mais recente (pode variar)
* Coluna `content` **nunca** é buscada pela API (privacidade)

---

## 5) Métricas e definições

### 5.1 Métricas de saúde do grupo

**(A) Última atividade do grupo**
* `effective_ts = COALESCE(message_timestamp, created_at)` (calculado em Pandas)
* `last_message_at(group) = max(effective_ts)`

**(B) Inatividade por faixa (buckets)**
* `Ativo`: last_message_at dentro de 1h
* `> 1h`: entre 1h e 3h
* `> 3h`: entre 3h e 6h
* `> 6h`: entre 6h e 24h
* `> 24h`: mais de 24h
* `Nunca`: grupo sem nenhuma mensagem

**(C) Volume de mensagens**
* `msg_24h`, `msg_7d` por grupo (calculado em Pandas via groupby)

**(D) Tendência (queda/crescimento)**
* `trend_pct = (msg_this_7d - msg_prev_7d) / msg_prev_7d`
* Calculado buscando mensagens dos últimos 14 dias e separando em janelas

### 5.2 Métricas de engajamento do membro

**(A) Mensagens por membro**: count por sender+group no período
**(B) Dias ativos**: `nunique(date(effective_ts))` por sender
**(C) Push name**: último push_name cronologicamente (`last` no groupby ordenado)

---

## 6) Produto: telas e UX (Streamlit)

### 6.1 Navegação
* `st.navigation` com 4 páginas (Streamlit 1.36+)
* Sidebar compartilhada renderizada em `main.py` (persiste entre páginas)
* CSS injetado uma vez em `main.py` via `inject_css()`

### 6.2 Páginas implementadas

**Overview** (`1_overview.py`)
- 4 cards métricos (mensagens, grupos, risco >3h, risco >6h)
- Gráfico de barras volume/hora (7 dias, range completo)
- Ranking top 10 grupos
- Tabela grupos em risco com badges HTML

**Saúde dos Grupos** (`2_group_health.py`)
- Tabela completa de todos os grupos
- Multiselect por bucket de inatividade
- Badges de status + tendência

**Engajamento** (`3_engagement.py`)
- Radio toggle 7d/30d
- Ranking membros com push_name, grupo, msgs, dias ativos
- Filtra por grupo selecionado na sidebar

**Detalhe do Grupo** (`4_group_detail.py`)
- Seletor de grupo (se não selecionado na sidebar)
- 4 cards: última msg, msgs 24h, msgs 7d, tendência
- Gráfico série temporal horária (7 dias)
- Tabela top membros

---

## 7) Requisitos técnicos

### 7.1 Stack
* Python 3.12+, Streamlit 1.36+, supabase-py 2.x, Pandas, Plotly
* Docker (Dockerfile + docker-compose.yml)

### 7.2 Performance e cache
* `@st.cache_data(ttl=60)` para dados voláteis (mensagens)
* `@st.cache_data(ttl=120)` para dados estáveis (grupos, tendências)
* `@st.cache_resource` para o cliente Supabase
* Paginação automática (1000 rows/page) na camada de dados
* Seleciona apenas colunas necessárias (nunca `content`)

### 7.3 Segurança e privacidade
* Coluna `content` nunca é buscada
* `.env` com credenciais gitignored
* Container Docker sem credenciais embutidas (via env_file)

---

## 8) Regras de negócio e edge cases

### 8.1 Mensagens sem timestamp
* Se `message_timestamp` for nulo, usar `created_at`
* Implementado via `_effective_ts()` em repo.py

### 8.2 Grupo sem mensagens
* `last_message_at = NaT`, `inactive_seconds = None`
* Classificado como `InactivityBucket.NEVER` ("Nunca teve mensagem")
* Aparece no topo das listas de inatividade

### 8.3 Push name variável
* Dados ordenados por `effective_ts` antes do groupby
* `last` aggregation retorna o push_name mais recente

### 8.4 Grupos sem subject
* Exibidos como "(sem nome)" na sidebar

---

## 9) Critérios de aceite (MVP)

1. Sistema conecta no Supabase via `.env` e carrega sem erro
2. Overview mostra cards corretos + tabela de risco + gráfico 7 dias
3. Saúde lista todos os grupos com métricas e filtro por faixa
4. Engajamento mostra ranking de membros (7d/30d)
5. Detalhe exibe série temporal e top membros de um grupo
6. Gráficos horários mostram range completo de 7 dias (168h)
7. Design: sem sombras, tipografia compacta, cores slate/blue
8. Funciona em Docker (`docker compose up --build`)
