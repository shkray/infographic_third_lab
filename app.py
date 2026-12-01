# -*- coding: utf-8 -*-
"""
Лабораторная работа № 3 — ИИ-визуализация
Датасет: Student Performance (UCI), student-mat.csv — успеваемость 395 учеников
двух португальских школ по математике.
"""
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
import matplotlib.pyplot as plt
import streamlit as st

st.set_page_config(page_title="Успеваемость школьников — ЛР3", layout="wide")

CATS = ['неудовл. (0–9)', 'удовлетворительно (10–13)', 'хорошо (14–15)', 'отлично (16–20)']
CAT_COLORS = ['#d97b6c', '#f2c14e', '#7fb3d5', '#00b28a']
STUDY_MAP = {1: '<2 ч', 2: '2–5 ч', 3: '5–10 ч', 4: '>10 ч'}
SCHOOL_MAP = {'GP': 'Gabriel Pereira (GP)', 'MS': 'Mousinho da Silveira (MS)'}


@st.cache_data
def load_data():
    df = pd.read_csv('student-mat.csv', sep=';')
    df['study_cat'] = df['studytime'].map(STUDY_MAP)
    return df


def grade_cat(g):
    if g <= 9:
        return CATS[0]
    if g <= 13:
        return CATS[1]
    if g <= 15:
        return CATS[2]
    return CATS[3]


def sankey_fig(d):
    labels = [f'{p} · {c}' for p in ['G1', 'G2', 'G3'] for c in CATS]
    idx = {lab: k for k, lab in enumerate(labels)}
    d = d.copy()
    d['c1'] = d['G1'].map(grade_cat)
    d['c2'] = d['G2'].map(grade_cat)
    d['c3'] = d['G3'].map(grade_cat)
    src, tgt, val = [], [], []
    for pa, pb, a, b in [('G1', 'G2', 'c1', 'c2'), ('G2', 'G3', 'c2', 'c3')]:
        for (va, vb), n in d.groupby([a, b]).size().items():
            src.append(idx[f'{pa} · {va}'])
            tgt.append(idx[f'{pb} · {vb}'])
            val.append(int(n))
    colors = [CAT_COLORS[CATS.index(lab.split(' · ')[1])] for lab in labels]
    fig = go.Figure(go.Sankey(
        arrangement='snap',
        node=dict(label=labels, color=colors, pad=12, thickness=18,
                  line=dict(color='white', width=1)),
        link=dict(source=src, target=tgt, value=val,
                  color='rgba(120,130,140,0.25)')))
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=520,
                      font=dict(size=13))
    return fig


def sunburst_fig(d):
    rows = []
    for (sc, sx, ad), g in d.groupby(['school', 'sex', 'address']):
        rows.append([f'{sc}|{sx}|{ad}', f'{sc}|{sx}', len(g), g['G3'].mean()])
    for (sc, sx), g in d.groupby(['school', 'sex']):
        rows.append([f'{sc}|{sx}', sc, len(g), g['G3'].mean()])
    for sc, g in d.groupby('school'):
        rows.append([sc, '', len(g), g['G3'].mean()])
    sdf = pd.DataFrame(rows, columns=['id', 'parent', 'n', 'g3'])

    def disp(x):
        parts = x.split('|')
        last = parts[-1]
        if len(parts) == 1:
            return SCHOOL_MAP.get(last, last)
        if len(parts) == 2:
            return {'F': 'девушки', 'M': 'юноши'}.get(last, last)
        return {'U': 'город', 'R': 'село'}.get(last, last)

    return sdf, disp


df = load_data()

# ---------- Шапка ----------
st.title('Успеваемость школьников: кто учится, как меняются оценки и что с ними связано')
st.markdown(
    'Датасет **Student Performance** (UCI, student-mat.csv): успеваемость 395 учеников '
    'двух португальских школ по математике. Одна строка — один ученик; G1, G2 — оценки '
    'за 1-й и 2-й периоды, G3 — итоговая оценка за год (шкала 0–20). '
    'Источник: archive.ics.uci.edu/dataset/320/student+performance.')

# ---------- Фильтры ----------
st.sidebar.header('Фильтры')
schools = st.sidebar.multiselect(
    'Школа', options=list(SCHOOL_MAP), default=list(SCHOOL_MAP),
    format_func=lambda k: SCHOOL_MAP[k])
study = st.sidebar.multiselect(
    'Время на учёбу в неделю', options=[1, 2, 3, 4], default=[1, 2, 3, 4],
    format_func=lambda k: STUDY_MAP[k])
sex = st.sidebar.multiselect(
    'Пол', options=['F', 'M'], default=['F', 'M'],
    format_func=lambda k: {'F': 'девушки', 'M': 'юноши'}[k])

f = df[df['school'].isin(schools) & df['studytime'].isin(study) & df['sex'].isin(sex)]

c1, c2, c3 = st.columns(3)
c1.metric('Учеников в выборке', len(f))
c2.metric('Средний итоговый балл G3', f"{f['G3'].mean():.1f}".replace('.', ',') if len(f) else '—')
share_bad = (f['G3'] <= 9).mean() * 100 if len(f) else 0
c3.metric('Доля неудовлетворительных G3', f'{share_bad:.0f}%'.replace('.', ','))

if len(f) < 10:
    st.warning('В выборке слишком мало учеников — ослабьте фильтры.')
    st.stop()

# ---------- Вопрос 1: Санкей ----------
st.header('1. Как меняется успеваемость от периода к периоду?')
st.markdown('**Санкей, три этапа: G1 → G2 → G3.** Толщина потока — число учеников, '
            'перешедших между категориями оценок. Наведите курсор на поток.')
st.plotly_chart(sankey_fig(f), use_container_width=True)
st.info('**Вывод.** Средний балл за год немного снижается: в полной выборке с 10,9 (G1) до '
        '10,4 (G3); 40% учеников ухудшили результат, 36% — улучшили. При этом 38 из 142 '
        'учеников с «неудовлетворительно» за первый период выбрались в «удовлетворительно», '
        'а 43 ученика из средних категорий, наоборот, скатились в «неудовлетворительно». '
        'Переключайте фильтры слева — потоки перестраиваются под выбранную группу.')

# ---------- Вопрос 2: Sunburst ----------
st.header('2. Из кого состоит выборка и как различаются группы?')
st.markdown('**Sunburst: иерархия «школа → пол → место жительства».** Размер сектора — '
            'число учеников, цвет — средний итоговый балл G3 группы. Клик по сектору '
            'раскрывает детализацию.')
sdf, disp = sunburst_fig(f)
fig2 = go.Figure(go.Sunburst(
    ids=sdf['id'], parents=sdf['parent'], values=sdf['n'],
    labels=[disp(x) for x in sdf['id']],
    marker=dict(colors=sdf['g3'],
                colorscale=[[0, '#d97b6c'], [0.5, '#f2c14e'], [1, '#00b28a']],
                cmin=8, cmax=12,
                colorbar=dict(title='средний G3', thickness=12)),
    branchvalues='total',
    hovertemplate='%{label}<br>учеников: %{value}<br>средний G3: %{color:.1f}<extra></extra>'))
fig2.update_layout(margin=dict(l=0, r=0, t=10, b=10), height=560)
st.plotly_chart(fig2, use_container_width=True)
st.info('**Вывод.** 88% исходной выборки — школа GP (349 из 395). Самые успешные группы — '
        'городские юноши в обеих школах (средний G3 = 11,3), самые слабые — юноши из '
        'сельской местности школы MS (8,6). Городские ученики в среднем учатся лучше '
        'сельских при сопоставимом поле и школе.')

# ---------- Вопрос 3: Beeswarm ----------
st.header('3. Связано ли время на учёбу с итоговой оценкой?')
st.markdown('**Beeswarm.** Каждая точка — один ученик; точки раздвигаются, чтобы показать '
            'плотность распределения. Горизонтальная черта — средний балл группы.')
fig3, ax = plt.subplots(figsize=(9, 4.8))
order = ['<2 ч', '2–5 ч', '5–10 ч', '>10 ч']
sns.swarmplot(data=f, x='study_cat', y='G3', order=order,
              size=3.6, color='#009e79', alpha=0.75, ax=ax)
means = f.groupby('study_cat')['G3'].mean().reindex(order)
for i, m in enumerate(means):
    if pd.notna(m):
        ax.hlines(m, i - 0.32, i + 0.32, color='#22282e', lw=2)
        ax.text(i, m + 0.55, f'среднее {m:.1f}'.replace('.', ','),
                ha='center', fontsize=9.5, color='#22282e')
ax.set_xlabel('Время на учёбу в неделю')
ax.set_ylabel('Итоговая оценка G3 (0–20)')
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
st.pyplot(fig3)
st.info('**Вывод.** Средний G3 растёт от 10,0–10,2 у занимающихся до 5 часов в неделю до '
        '11,3–11,4 у занимающихся 5 и более часов. Разброс при этом остаётся большим: '
        'время на учёбу сдвигает распределение вверх, но не гарантирует высокую оценку.')

# ---------- Вопрос 4: Bubble ----------
st.header('4. Как пропуски связаны с успеваемостью?')
st.markdown('**Bubble-диаграмма.** Оси — среднее число пропусков и средний G3 группы '
            '«школа × время на учёбу», площадь пузырька — число учеников в группе.')
bub = (f.groupby(['school', 'studytime'])
        .agg(abs_mean=('absences', 'mean'), g3_mean=('G3', 'mean'), n=('G3', 'size'))
        .reset_index())
traces = []
for sc, color, edge in [('GP', '#009e79', '#00735a'), ('MS', '#f2c14e', '#b8860b')]:
    g = bub[bub['school'] == sc]
    if len(g):
        traces.append(go.Scatter(
            x=g['abs_mean'], y=g['g3_mean'], text=g['studytime'].map(STUDY_MAP),
            name=SCHOOL_MAP[sc], mode='markers',
            marker=dict(size=g['n'], sizemode='area', sizeref=0.35,
                        color=color, opacity=0.8, line=dict(color=edge, width=1.5)),
            hovertemplate=('время на учёбу: %{text}<br>средние пропуски: %{x:.1f}'
                           '<br>средний G3: %{y:.1f}<extra></extra>')))
fig4 = go.Figure(traces)
fig4.update_layout(height=480, margin=dict(l=20, r=20, t=10, b=10),
                   xaxis_title='Среднее число пропусков в группе',
                   yaxis_title='Средний итоговый балл G3',
                   legend=dict(orientation='h', y=-0.2))
st.plotly_chart(fig4, use_container_width=True)
st.info('**Вывод.** Внутри крупной школы GP группы с большим числом пропусков имеют более '
        'низкий средний балл. Школа MS выбивается из закономерности: при меньшем среднем '
        'числе пропусков её результаты заметно хуже — значит, дело не только в посещаемости.')

st.caption('Графики построены с помощью ИИ (Python: Plotly, Seaborn, Streamlit); '
           'числа сверены с исходным CSV. Лабораторная работа № 3 · ЭОС «МГТУ СТАНКИН», 2026.')
