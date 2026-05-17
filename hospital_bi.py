import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import requests

# ─────────────────────────────────────────
#  CONFIGURAÇÃO DA PÁGINA
# ─────────────────────────────────────────
st.set_page_config(
    page_title="Hospital Inteligente — BI Multiagente",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────
#  CSS PERSONALIZADO
# ─────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; }

    .main { background-color: #f0f4fc; }
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

    /* Header */
    .hosp-header {
        background: linear-gradient(135deg, #0f2557 0%, #1e3a8a 60%, #1d4ed8 100%);
        border-radius: 14px; padding: 20px 28px;
        display: flex; align-items: center; justify-content: space-between;
        margin-bottom: 1.5rem;
    }
    .hosp-header h1 { color: white; font-size: 1.4rem; font-weight: 700; margin: 0; }
    .hosp-header p  { color: #93c5fd; font-size: 0.82rem; margin: 4px 0 0; }
    .live-pill {
        background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.25);
        border-radius: 20px; padding: 5px 14px; color: #e0eaff; font-size: 0.8rem;
    }

    /* KPI cards */
    .kpi-box {
        background: white; border-radius: 12px; padding: 16px 18px;
        border: 1px solid #e2e8f0; margin-bottom: 0;
    }
    .kpi-label { font-size: 0.78rem; color: #64748b; font-weight: 600;
                 text-transform: uppercase; letter-spacing: 0.4px; margin-bottom: 4px; }
    .kpi-value { font-size: 2rem; font-weight: 700; color: #0f2557; line-height: 1; }
    .kpi-delta-up   { font-size: 0.78rem; color: #16a34a; margin-top: 4px; }
    .kpi-delta-down { font-size: 0.78rem; color: #dc2626; margin-top: 4px; }
    .kpi-delta-neu  { font-size: 0.78rem; color: #64748b; margin-top: 4px; }

    /* Agent cards */
    .agent-card {
        background: white; border-radius: 12px; padding: 16px;
        border: 1px solid #e2e8f0; cursor: pointer; transition: all 0.2s;
        height: 100%;
    }
    .agent-card:hover { border-color: #3b82f6; box-shadow: 0 4px 12px rgba(59,130,246,0.1); }
    .agent-card-director { border-color: #7c3aed !important; background: #faf5ff; }

    .agent-icon {
        width: 40px; height: 40px; border-radius: 10px;
        display: flex; align-items: center; justify-content: center;
        font-size: 1.3rem; margin-bottom: 10px;
    }
    .icon-med  { background: #dbeafe; }
    .icon-fin  { background: #dcfce7; }
    .icon-atd  { background: #fef3c7; }
    .icon-dir  { background: #ede9fe; }

    .agent-name { font-size: 0.95rem; font-weight: 700; color: #0f172a; }
    .agent-role { font-size: 0.78rem; color: #64748b; margin: 2px 0 8px; }

    /* Output panels */
    .output-med  { background:#eff6ff; border-left:4px solid #3b82f6; border-radius:10px; padding:14px; margin-bottom:10px; }
    .output-fin  { background:#f0fdf4; border-left:4px solid #22c55e; border-radius:10px; padding:14px; margin-bottom:10px; }
    .output-atd  { background:#fffbeb; border-left:4px solid #f59e0b; border-radius:10px; padding:14px; margin-bottom:10px; }
    .output-dir  { background:#f5f3ff; border-left:4px solid #7c3aed; border-radius:10px; padding:14px; margin-bottom:10px; }

    .output-agent-name { font-size:0.78rem; font-weight:700; margin-bottom:5px; }
    .out-med .output-agent-name { color:#1d4ed8; }
    .out-fin .output-agent-name { color:#15803d; }
    .out-atd .output-agent-name { color:#b45309; }
    .out-dir .output-agent-name { color:#6d28d9; }

    /* Status badges */
    .badge-critico  { background:#fee2e2; color:#991b1b; border-radius:20px; padding:2px 10px; font-size:0.75rem; font-weight:600; }
    .badge-estavel  { background:#dcfce7; color:#166534; border-radius:20px; padding:2px 10px; font-size:0.75rem; font-weight:600; }
    .badge-obs      { background:#fef3c7; color:#92400e; border-radius:20px; padding:2px 10px; font-size:0.75rem; font-weight:600; }
    .badge-intern   { background:#dbeafe; color:#1e40af; border-radius:20px; padding:2px 10px; font-size:0.75rem; font-weight:600; }
    .badge-alta     { background:#e0e7ff; color:#3730a3; border-radius:20px; padding:2px 10px; font-size:0.75rem; font-weight:600; }

    /* Section title */
    .sec-title {
        font-size:0.75rem; font-weight:700; text-transform:uppercase;
        letter-spacing:0.8px; color:#1e40af; border-left:4px solid #3b82f6;
        padding-left:10px; margin:1.2rem 0 0.8rem;
    }

    /* Stmetric override */
    [data-testid="metric-container"] {
        background: white; border-radius: 12px;
        border: 1px solid #e2e8f0; padding: 14px;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
#  BASE DE DADOS (simulada)
# ─────────────────────────────────────────
@st.cache_data
def load_pacientes():
    return pd.DataFrame([
        {"ID":"P-0041","Paciente":"Ana Souza",      "Idade":67,"Especialidade":"Cardiologia",  "Status":"Crítico",   "Entrada":"07:14","Risco":9},
        {"ID":"P-0042","Paciente":"João Lima",       "Idade":34,"Especialidade":"Ortopedia",    "Status":"Estável",   "Entrada":"08:02","Risco":3},
        {"ID":"P-0043","Paciente":"Maria Oliveira",  "Idade":52,"Especialidade":"Clínica Geral","Status":"Obs.",      "Entrada":"08:45","Risco":5},
        {"ID":"P-0044","Paciente":"Carlos Ramos",    "Idade":78,"Especialidade":"Neurologia",   "Status":"Internado", "Entrada":"06:30","Risco":8},
        {"ID":"P-0045","Paciente":"Patrícia Neves",  "Idade":29,"Especialidade":"Emergência",   "Status":"Alta",      "Entrada":"09:10","Risco":2},
        {"ID":"P-0046","Paciente":"Lucas Freitas",   "Idade":45,"Especialidade":"Clínica Geral","Status":"Obs.",      "Entrada":"09:25","Risco":4},
        {"ID":"P-0047","Paciente":"Fernanda Costa",  "Idade":61,"Especialidade":"Cirurgia",     "Status":"Crítico",   "Entrada":"06:00","Risco":9},
        {"ID":"P-0048","Paciente":"Roberto Silva",   "Idade":55,"Especialidade":"Cardiologia",  "Status":"Internado", "Entrada":"10:00","Risco":6},
        {"ID":"P-0049","Paciente":"Camila Torres",   "Idade":38,"Especialidade":"Neurologia",   "Status":"Estável",   "Entrada":"10:30","Risco":3},
        {"ID":"P-0050","Paciente":"José Martins",    "Idade":70,"Especialidade":"Clínica Geral","Status":"Obs.",      "Entrada":"11:00","Risco":5},
    ])

@st.cache_data
def load_exames():
    return pd.DataFrame([
        {"ID":"E-0201","Paciente":"Ana Souza",     "Exame":"Ecocardiograma",  "Solicitado":"07:30","Status":"Urgente",      "Resultado":"Pendente"},
        {"ID":"E-0202","Paciente":"Carlos Ramos",  "Exame":"Tomografia",      "Solicitado":"07:00","Status":"Em andamento", "Resultado":"—"},
        {"ID":"E-0203","Paciente":"João Lima",      "Exame":"Raio-X Joelho",   "Solicitado":"08:15","Status":"Concluído",    "Resultado":"Fratura G1"},
        {"ID":"E-0204","Paciente":"Maria Oliveira", "Exame":"Hemograma",       "Solicitado":"09:00","Status":"Concluído",    "Resultado":"Normal"},
        {"ID":"E-0205","Paciente":"Lucas Freitas",  "Exame":"Glicemia",        "Solicitado":"09:20","Status":"Em andamento", "Resultado":"—"},
        {"ID":"E-0206","Paciente":"Fernanda Costa", "Exame":"Ressonância",     "Solicitado":"06:30","Status":"Urgente",      "Resultado":"Pendente"},
        {"ID":"E-0207","Paciente":"Roberto Silva",  "Exame":"Holter 24h",      "Solicitado":"10:10","Status":"Em andamento", "Resultado":"—"},
    ])

@st.cache_data
def load_filas():
    return pd.DataFrame([
        {"Setor":"Emergência",    "Aguardando":22,"Tempo_Medio":18,"Meta":20,"Status":"OK"},
        {"Setor":"Clínica Geral", "Aguardando":41,"Tempo_Medio":52,"Meta":30,"Status":"Crítico"},
        {"Setor":"Laboratório",   "Aguardando":18,"Tempo_Medio":35,"Meta":30,"Status":"Atenção"},
        {"Setor":"Radiologia",    "Aguardando":9, "Tempo_Medio":22,"Meta":25,"Status":"OK"},
        {"Setor":"Cirurgia",      "Aguardando":5, "Tempo_Medio":120,"Meta":90,"Status":"Atenção"},
    ])

@st.cache_data
def load_internacoes():
    return pd.DataFrame([
        {"Leito":"UTI-03","Paciente":"Carlos Ramos",   "Dias":4,"Diagnostico":"AVC Isquêmico",     "Custo":12400,"Status":"Crítico"},
        {"Leito":"ENF-12","Paciente":"Ana Souza",      "Dias":1,"Diagnostico":"IAM",               "Custo":3200, "Status":"Internado"},
        {"Leito":"ENF-07","Paciente":"Pedro Alves",    "Dias":6,"Diagnostico":"Pneumonia",         "Custo":7800, "Status":"Estável"},
        {"Leito":"UTI-01","Paciente":"Fernanda Costa", "Dias":2,"Diagnostico":"Trauma Múltiplo",   "Custo":9100, "Status":"Crítico"},
        {"Leito":"ENF-20","Paciente":"José Martins",   "Dias":3,"Diagnostico":"Diabetes descomp.", "Custo":4500, "Status":"Obs."},
    ])

@st.cache_data
def load_atendimentos_semana():
    dias = ["Seg","Ter","Qua","Qui","Sex","Sáb","Dom"]
    return pd.DataFrame({
        "Dia": dias,
        "Clínica Geral": [48,52,45,61,55,38,29],
        "Emergência":    [32,28,35,30,27,41,38],
        "Cirurgia":      [12,15,10,14,18,8,5],
    })

@st.cache_data
def load_custos_mensais():
    meses = ["Jan","Fev","Mar","Abr","Mai","Jun","Jul","Ago","Set","Out","Nov","Dez"]
    np.random.seed(42)
    base = 130000
    return pd.DataFrame({
        "Mês": meses,
        "Custo": [base + np.random.randint(-10000, 20000) for _ in meses],
        "Meta":  [145000]*12,
    })


# ─────────────────────────────────────────
#  RESPOSTAS DOS AGENTES
# ─────────────────────────────────────────
AGENT_RESPONSES = {
    "medico": {
        "titulo": "🩺 Agente Médico",
        "css_class": "output-med",
        "resposta": """
**Análise Clínica — Base de Pacientes e Exames**

📋 **Situação atual:**
- 247 pacientes ativos, **18 em estado crítico** (+4 nas últimas 6h)
- Ocupação de UTI em **100%** (UTI-01 e UTI-03)

🚨 **Prioridades imediatas:**
1. **Ana Souza (P-0041)** — IAM confirmado. Ecocardiograma (E-0201) ainda PENDENTE há 2h. Risco de deterioração cardíaca. **Ação: acionar cardiologista de plantão imediatamente.**
2. **Fernanda Costa (P-0047)** — Trauma múltiplo, ressonância (E-0206) urgente pendente. Avaliar necessidade de cirurgia de emergência.
3. **Carlos Ramos (P-0044)** — AVC isquêmico, 4 dias em UTI. Tomografia em andamento. Monitorar evolução neurológica.

✅ **Situação controlada:**
- João Lima (fratura G1 confirmada, aguarda ortopedia)
- Maria Oliveira e Lucas Freitas com hemograma e glicemia normais

**Recomendação ao Agente Diretor:** Abrir protocolo crítico para E-0201 e E-0206.
"""
    },
    "financeiro": {
        "titulo": "💰 Agente Financeiro",
        "css_class": "output-fin",
        "resposta": """
**Análise Financeira — Custos e Eficiência Hospitalar**

📊 **Resumo do dia:**
- Custo diário: **R$ 142.000** (3% abaixo da meta de R$ 145.000) ✅
- Custo total de internações ativas: **R$ 37.000**

💸 **Análise de custos por setor:**
- **UTI:** R$ 21.500 (58% do custo de internações) — 2 pacientes críticos
- **Enfermaria:** R$ 15.500 — 3 pacientes estáveis

⚠️ **Alertas financeiros:**
1. Ocupação de leitos em **84%** → se ultrapassar 90%, custo extra estimado de **R$ 28.000/dia** (necessidade de leitos temporários)
2. Carlos Ramos (6 dias previstos) → custo total estimado: **R$ 18.600** (UTI-03)
3. Exames urgentes pendentes (E-0201, E-0206) → cada hora de atraso aumenta risco de complicações com custo médio de R$ 12.000 em cirurgia de emergência

📈 **Projeção mensal:**
- Tendência atual: **R$ 4,26M/mês** (dentro do budget de R$ 4,35M)

**Recomendação ao Agente Diretor:** Priorizar altas na enfermaria para controlar ocupação.
"""
    },
    "atendimento": {
        "titulo": "⏱️ Agente Atendimento",
        "css_class": "output-atd",
        "resposta": """
**Análise de Filas e Tempo de Espera**

📋 **Status atual das filas:**

| Setor | Aguardando | Tempo | Meta | Status |
|-------|-----------|-------|------|--------|
| Emergência | 22 | 18 min | 20 min | ✅ OK |
| Clínica Geral | 41 | **52 min** | 30 min | 🔴 Crítico |
| Laboratório | 18 | 35 min | 30 min | 🟡 Atenção |
| Radiologia | 9 | 22 min | 25 min | ✅ OK |
| Cirurgia | 5 | 120 min | 90 min | 🟡 Atenção |

🚨 **Gargalo crítico — Clínica Geral:**
- 41 pacientes aguardando, **22 minutos acima da meta**
- Causa provável: 2 médicos da Clínica Geral desviados para Emergência às 09:00h
- Impacto: risco de abandono de fila (estimativa: 8 pacientes/hora)

🛠️ **Ações recomendadas:**
1. Redirecionar 2 clínicos gerais da triagem para atendimento direto (redução estimada: 20 min em 40 minutos)
2. Acionar médico residente para suporte ao Laboratório
3. Revisar escala da Cirurgia — tempo de 120 min indica falta de sala disponível

**Recomendação ao Agente Diretor:** Acionar protocolo de reforço de equipe para Clínica Geral.
"""
    },
    "diretor": {
        "titulo": "👑 Agente Diretor — Decisão Executiva Consolidada",
        "css_class": "output-dir",
        "resposta": """
**RELATÓRIO EXECUTIVO CONSOLIDADO — Sistema Hospitalar Inteligente**

*Baseado nas análises do Agente Médico, Financeiro e de Atendimento*

---

### 🎯 DECISÕES PRIORITÁRIAS (próximas 2 horas):

**1. EMERGÊNCIA CLÍNICA** *(Agente Médico)*
- ✅ Acionar cardiologista de plantão imediatamente para Ana Souza (IAM + ecocardiograma pendente)
- ✅ Liberar sala de ressonância para Fernanda Costa (trauma múltiplo)
- Prazo: **imediato**

**2. GARGALO DE ATENDIMENTO** *(Agente Atendimento)*
- ✅ Realocar 2 clínicos gerais da triagem para atendimento direto
- ✅ Acionar residente para suporte ao laboratório
- Meta: reduzir fila da Clínica Geral de 52 min → 30 min em 60 minutos

**3. CONTROLE DE OCUPAÇÃO** *(Agente Financeiro)*
- ✅ Revisar altas pendentes em ENF-07 (Pedro Alves, 6 dias, estável) e ENF-20 (José Martins)
- ✅ Congelar internações eletivas até ocupação < 80%
- Objetivo: evitar custo extra de R$ 28.000/dia

---

### 📊 INDICADORES DO TURNO:
- 🔴 **Risco operacional:** ALTO (ocupação 84%, 2 filas acima da meta)
- 🟡 **Risco financeiro:** MODERADO (dentro do orçamento, mas frágil)
- 🔴 **Risco clínico:** ALTO (2 exames urgentes pendentes)

---

**Status geral do hospital: ⚠️ ATENÇÃO — Intervenção necessária nas próximas 2 horas**
"""
    }
}


# ─────────────────────────────────────────
#  CHAMADA À API DO CLAUDE (Anthropic)
# ─────────────────────────────────────────
def chamar_claude(prompt_agente: str, dados_contexto: str) -> str:
    """Chama a API do Claude para análise real do agente."""
    api_key = st.session_state.get("api_key", "")
    if not api_key:
        return None

    system_prompt = f"""Você é um agente especialista em um sistema hospitalar inteligente de BI.
Analise os dados fornecidos e responda de forma executiva, objetiva e com insights acionáveis.
Use markdown para formatar sua resposta. Seja direto e foque em decisões práticas."""

    payload = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 1000,
        "system": system_prompt,
        "messages": [{"role": "user", "content": f"{prompt_agente}\n\nDados do sistema:\n{dados_contexto}"}]
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01"
    }

    try:
        resp = requests.post("https://api.anthropic.com/v1/messages", json=payload, headers=headers, timeout=30)
        if resp.status_code == 200:
            return resp.json()["content"][0]["text"]
        else:
            return f"❌ Erro na API: {resp.status_code} — {resp.text[:200]}"
    except Exception as e:
        return f"❌ Erro de conexão: {str(e)}"


def montar_contexto(df_pac, df_exa, df_fil, df_int):
    return f"""
PACIENTES ({len(df_pac)} registros):
{df_pac[['ID','Paciente','Idade','Especialidade','Status','Risco']].to_string(index=False)}

EXAMES ({len(df_exa)} registros):
{df_exa[['ID','Paciente','Exame','Status','Resultado']].to_string(index=False)}

FILAS ({len(df_fil)} setores):
{df_fil.to_string(index=False)}

INTERNAÇÕES ({len(df_int)} leitos):
{df_int.to_string(index=False)}

KPIs: 247 pacientes hoje | Ocupação leitos: 84% | Custo diário: R$142.000 | Exames pendentes: 53 | Tempo médio espera: 38 min | Críticos: 18
"""


# ─────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🏥 Hospital Inteligente")
    st.markdown("**Sistema BI Multiagente**")
    st.divider()

    st.markdown("#### 🔑 API Key (opcional)")
    api_key_input = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        help="Cole sua API Key para ativar análise real com Claude. Sem ela, os agentes usam dados simulados."
    )
    if api_key_input:
        st.session_state["api_key"] = api_key_input
        st.success("✅ API Key configurada!")
    else:
        st.info("💡 Sem API Key: agentes usam análises pré-definidas.")

    st.divider()
    st.markdown("#### 📁 Base de Dados")
    tab_sel = st.radio("Visualizar tabela:", ["Pacientes","Exames","Filas","Internações"])

    st.divider()
    st.markdown("#### 🤖 Agentes Disponíveis")
    st.markdown("🩺 **Agente Médico** — Sintomas e exames")
    st.markdown("💰 **Agente Financeiro** — Custos")
    st.markdown("⏱️ **Agente Atendimento** — Filas")
    st.markdown("👑 **Agente Diretor** — Consolida tudo")

    st.divider()
    st.caption(f"Atualizado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    st.caption("Projeto Final — Disciplina de BI")


# ─────────────────────────────────────────
#  CARREGAR DADOS
# ─────────────────────────────────────────
df_pac  = load_pacientes()
df_exa  = load_exames()
df_fil  = load_filas()
df_int  = load_internacoes()
df_sem  = load_atendimentos_semana()
df_cus  = load_custos_mensais()


# ─────────────────────────────────────────
#  HEADER
# ─────────────────────────────────────────
st.markdown("""
<div class="hosp-header">
    <div>
        <h1>🏥 Hospital Inteligente — Sistema BI Multiagente</h1>
        <p>Arquitetura com 4 Agentes de IA · Base: Pacientes · Exames · Filas · Internações · Projeto Final BI</p>
    </div>
    <div class="live-pill">🟢 Sistema ativo</div>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────
#  KPIs
# ─────────────────────────────────────────
st.markdown('<div class="sec-title">📊 KPIs — Indicadores em Tempo Real</div>', unsafe_allow_html=True)

k1, k2, k3, k4, k5, k6 = st.columns(6)
with k1:
    st.metric("👥 Pacientes hoje",    "247",     "+12% vs ontem")
with k2:
    st.metric("⏱️ Espera média",      "38 min",  "+8min acima da meta", delta_color="inverse")
with k3:
    st.metric("🛏️ Leitos ocupados",   "84%",     "Alerta > 80%", delta_color="inverse")
with k4:
    st.metric("🔬 Exames pendentes",  "53",      "Estável", delta_color="off")
with k5:
    st.metric("💰 Custo diário",      "R$142k",  "-3% vs meta")
with k6:
    st.metric("🚨 Críticos",          "18",      "+4 nas últimas 6h", delta_color="inverse")


# ─────────────────────────────────────────
#  GRÁFICOS
# ─────────────────────────────────────────
st.markdown('<div class="sec-title">📈 Dashboards Analíticos</div>', unsafe_allow_html=True)
col_g1, col_g2 = st.columns(2)

with col_g1:
    df_melt = df_sem.melt(id_vars="Dia", var_name="Especialidade", value_name="Atendimentos")
    fig1 = px.bar(
        df_melt, x="Dia", y="Atendimentos", color="Especialidade",
        title="Atendimentos por Especialidade (semana)",
        color_discrete_map={"Clínica Geral":"#3b82f6","Emergência":"#22c55e","Cirurgia":"#f59e0b"},
        barmode="group", height=300
    )
    fig1.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(t=40, b=20, l=20, r=20), font_family="Plus Jakarta Sans"
    )
    st.plotly_chart(fig1, use_container_width=True)

with col_g2:
    fig2 = px.pie(
        values=[48,22,18,12],
        names=["Pessoal","Medicamentos","Equipamentos","Outros"],
        title="Custos Hospitalares por Categoria",
        color_discrete_sequence=["#3b82f6","#22c55e","#f59e0b","#7c3aed"],
        hole=0.45, height=300
    )
    fig2.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(t=40, b=20, l=20, r=20), font_family="Plus Jakarta Sans"
    )
    st.plotly_chart(fig2, use_container_width=True)

col_g3, col_g4 = st.columns(2)

with col_g3:
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(
        x=df_cus["Mês"], y=df_cus["Custo"], mode="lines+markers",
        name="Custo Real", line=dict(color="#3b82f6", width=2.5),
        marker=dict(size=6)
    ))
    fig3.add_trace(go.Scatter(
        x=df_cus["Mês"], y=df_cus["Meta"], mode="lines",
        name="Meta", line=dict(color="#ef4444", width=1.5, dash="dash")
    ))
    fig3.update_layout(
        title="Evolução de Custos Mensais (R$)",
        plot_bgcolor="white", paper_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        margin=dict(t=40, b=20, l=20, r=20), height=280,
        font_family="Plus Jakarta Sans",
        yaxis=dict(tickformat=",.0f")
    )
    st.plotly_chart(fig3, use_container_width=True)

with col_g4:
    cores_fila = {"OK":"#22c55e","Atenção":"#f59e0b","Crítico":"#ef4444"}
    fig4 = px.bar(
        df_fil, x="Setor", y=["Tempo_Medio","Meta"],
        title="Tempo de Espera vs Meta por Setor (min)",
        color_discrete_map={"Tempo_Medio":"#3b82f6","Meta":"#f59e0b"},
        barmode="group", height=280
    )
    fig4.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(t=40, b=20, l=20, r=20),
        font_family="Plus Jakarta Sans",
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    st.plotly_chart(fig4, use_container_width=True)


# ─────────────────────────────────────────
#  BASE DE DADOS
# ─────────────────────────────────────────
st.markdown('<div class="sec-title">🗄️ Base de Dados</div>', unsafe_allow_html=True)

status_colors = {
    "Crítico":"🔴", "Estável":"🟢", "Obs.":"🟡",
    "Internado":"🔵", "Alta":"⚪", "OK":"🟢",
    "Atenção":"🟡", "Urgente":"🔴", "Em andamento":"🟡", "Concluído":"🟢"
}

if tab_sel == "Pacientes":
    df_show = df_pac.copy()
    df_show["Status"] = df_show["Status"].apply(lambda x: f"{status_colors.get(x,'⚪')} {x}")
    df_show["Risco"] = df_show["Risco"].apply(lambda x: "🔥" * min(x//3+1,3))
    st.dataframe(df_show.drop(columns=[]), use_container_width=True, hide_index=True)

elif tab_sel == "Exames":
    df_show = df_exa.copy()
    df_show["Status"] = df_show["Status"].apply(lambda x: f"{status_colors.get(x,'⚪')} {x}")
    st.dataframe(df_show, use_container_width=True, hide_index=True)

elif tab_sel == "Filas":
    df_show = df_fil.copy()
    df_show["Variação"] = df_show.apply(
        lambda r: f"+{r['Tempo_Medio']-r['Meta']} min acima" if r['Tempo_Medio']>r['Meta']
                  else f"-{r['Meta']-r['Tempo_Medio']} min abaixo", axis=1)
    df_show["Status"] = df_show["Status"].apply(lambda x: f"{status_colors.get(x,'⚪')} {x}")
    st.dataframe(df_show, use_container_width=True, hide_index=True)

else:
    df_show = df_int.copy()
    df_show["Status"] = df_show["Status"].apply(lambda x: f"{status_colors.get(x,'⚪')} {x}")
    df_show["Custo"] = df_show["Custo"].apply(lambda x: f"R$ {x:,.0f}")
    st.dataframe(df_show, use_container_width=True, hide_index=True)


# ─────────────────────────────────────────
#  AGENTES DE IA
# ─────────────────────────────────────────
st.markdown('<div class="sec-title">🤖 Organização de IA — Agentes Multiagente</div>', unsafe_allow_html=True)

col_a1, col_a2, col_a3, col_a4 = st.columns(4)

agente_sel = None

with col_a1:
    with st.container(border=True):
        st.markdown("🩺 **Agente Médico**")
        st.caption("Analisa sintomas, exames e prioridades clínicas")
        if st.button("Consultar Agente", key="btn_med", use_container_width=True):
            agente_sel = "medico"

with col_a2:
    with st.container(border=True):
        st.markdown("💰 **Agente Financeiro**")
        st.caption("Monitora custos hospitalares e eficiência orçamentária")
        if st.button("Consultar Agente", key="btn_fin", use_container_width=True):
            agente_sel = "financeiro"

with col_a3:
    with st.container(border=True):
        st.markdown("⏱️ **Agente Atendimento**")
        st.caption("Analisa filas, tempo de espera e gargalos operacionais")
        if st.button("Consultar Agente", key="btn_atd", use_container_width=True):
            agente_sel = "atendimento"

with col_a4:
    with st.container(border=True):
        st.markdown("👑 **Agente Diretor**")
        st.caption("Consolida todos os agentes e emite decisão executiva")
        if st.button("Relatório Completo", key="btn_dir", use_container_width=True, type="primary"):
            agente_sel = "diretor"


# ─────────────────────────────────────────
#  OUTPUT DOS AGENTES
# ─────────────────────────────────────────
if "ultimo_agente" not in st.session_state:
    st.session_state["ultimo_agente"] = None

if agente_sel:
    st.session_state["ultimo_agente"] = agente_sel

agente_ativo = st.session_state["ultimo_agente"]

if agente_ativo:
    st.markdown("---")
    st.markdown('<div class="sec-title">💬 Resposta dos Agentes</div>', unsafe_allow_html=True)

    tem_api = bool(st.session_state.get("api_key",""))

    agentes_para_mostrar = (
        ["medico","financeiro","atendimento","diretor"]
        if agente_ativo == "diretor"
        else [agente_ativo]
    )

    contexto = montar_contexto(df_pac, df_exa, df_fil, df_int)

    prompts_agentes = {
        "medico": "Você é o Agente Médico. Analise os dados clínicos dos pacientes e exames. Identifique prioridades, riscos e recomendações médicas imediatas.",
        "financeiro": "Você é o Agente Financeiro. Analise os custos hospitalares, internações e orçamento. Identifique riscos financeiros e oportunidades de otimização.",
        "atendimento": "Você é o Agente de Atendimento. Analise as filas por setor, tempos de espera e compare com as metas. Identifique gargalos e proponha soluções.",
        "diretor": "Você é o Agente Diretor. Consolide as análises médica, financeira e de atendimento. Emita um relatório executivo com decisões prioritárias e ações imediatas.",
    }

    for ag in agentes_para_mostrar:
        info = AGENT_RESPONSES[ag]
        with st.expander(info["titulo"], expanded=True):
            if tem_api:
                with st.spinner(f"Analisando com IA real..."):
                    resposta = chamar_claude(prompts_agentes[ag], contexto)
                if resposta:
                    st.markdown(resposta)
                else:
                    st.markdown(info["resposta"])
            else:
                st.markdown(info["resposta"])

else:
    st.info("👆 Clique em um dos agentes acima para ver a análise de IA.")


# ─────────────────────────────────────────
#  FOOTER
# ─────────────────────────────────────────
st.divider()
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    st.caption("🏥 Hospital Inteligente — Sistema BI Multiagente")
with col_f2:
    st.caption("📚 Projeto Final — Disciplina de Business Intelligence")
with col_f3:
    st.caption(f"🕐 {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
