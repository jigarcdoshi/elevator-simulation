"""Interactive viewer for elevator simulation output. Run: python -m streamlit run app.py"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

OUTPUT = Path(__file__).resolve().parent / 'output'
ALGORITHMS = {'Round Robin': 'roundrobin', 'Nearest Car': 'nearestcar', 'Cost-Based': 'costbased'}
COLORS = ['#2563eb', '#16a34a', '#d97706', '#9333ea', '#0891b2', '#db2777']

st.set_page_config(page_title='Elevator Simulation', layout='wide')
st.title('Elevator Simulation')
st.caption('Replay recorded elevator movements and compare dispatching strategies.')


def load_results():
    results = {}
    for label, folder in ALGORITHMS.items():
        directory = OUTPUT / folder
        try:
            positions = pd.read_csv(directory / 'positions.csv')
            summary = json.loads((directory / 'summary.json').read_text(encoding='utf-8'))
            cars = [c for c in positions.columns if c.startswith('E') and c[1:].isdigit()]
            if not cars or positions.empty or 'time' not in positions:
                raise ValueError('Missing time or elevator positions')
            positions = positions.sort_values('time').reset_index(drop=True)
            if positions['time'].duplicated().any():
                raise ValueError('Duplicate timestamps')
            floors = int(summary['num_floors'])
            if not positions[cars].apply(lambda c: c.between(1, floors).all()).all():
                raise ValueError('Floor outside building range')
            results[label] = (positions, summary, cars)
        except FileNotFoundError:
            continue
        except (ValueError, KeyError, TypeError, OSError) as exc:
            st.warning(f'{label}: {exc}')
    return results


def elevator_figure(positions, cars, floors, index):
    fig = go.Figure()
    row = positions.iloc[index]
    previous = positions.iloc[max(0, index - 1)]
    for i, car in enumerate(cars):
        color = COLORS[i % len(COLORS)]
        floor = int(row[car])
        direction = '↑' if floor > previous[car] else '↓' if floor < previous[car] else '–'
        fig.add_shape(type='rect', x0=i-.32, x1=i+.32, y0=.5, y1=floors+.5,
                      line=dict(color='rgba(128,128,128,.45)'), fillcolor='rgba(128,128,128,.06)', layer='below')
        fig.add_trace(go.Scatter(x=[i], y=[floor], mode='markers+text',
                      marker=dict(symbol='square', size=29, color=color),
                      text=[direction], textposition='middle center', textfont=dict(color='white', size=17),
                      name=car, hovertemplate=f'{car}: floor {floor}<extra></extra>'))
    fig.update_layout(height=min(850, max(450, floors*25)), showlegend=False,
                      margin=dict(l=45, r=20, t=15, b=40),
                      xaxis=dict(tickmode='array', tickvals=list(range(len(cars))), ticktext=cars,
                                 range=[-.6, len(cars)-.4], fixedrange=True, showgrid=False),
                      yaxis=dict(title='Floor', range=[.5, floors+.5], dtick=max(1, floors//25), fixedrange=True))
    return fig


results = load_results()
if not results:
    st.error('No simulation output found. Run the command below from the project root first.')
    st.code('python -m elevator_sim requests.csv --algorithm all')
    st.stop()

selected = st.sidebar.selectbox('Dispatcher', list(results))
positions, summary, cars = results[selected]
floors = int(summary['num_floors'])
last = len(positions)-1
st.sidebar.caption(f'{floors} floors · {len(cars)} elevators · capacity {summary.get("capacity", "N/A")}')
if st.session_state.get('active_algorithm') != selected:
    st.session_state.active_algorithm = selected
    st.session_state.frame_index = 0
    st.session_state.playing = False
st.session_state.frame_index = min(st.session_state.frame_index, last)

viewer, comparison = st.tabs(['Simulation viewer', 'Performance comparison'])
with viewer:
    a,b,c,d = st.columns(4)
    a.metric('Passengers served', summary.get('passenger_count', 0))
    b.metric('Average wait', f'{summary.get("wait_time", {}).get("avg", 0):.2f} ticks' if summary.get('wait_time') else 'N/A')
    c.metric('Average journey', f'{summary.get("total_time", {}).get("avg", 0):.2f} ticks' if summary.get('total_time') else 'N/A')
    d.metric('Completion', f'{summary.get("simulation_ticks", positions.time.iloc[-1])} ticks')
    speed = st.selectbox('Playback speed', [1, 2, 5, 10], index=1, format_func=lambda n: f'{n} ticks/sec')

    def advance(delta):
        st.session_state.playing = False
        st.session_state.frame_index = max(0, min(last, st.session_state.frame_index + delta))

    @st.fragment(run_every=1/speed)
    def playback():
        if st.session_state.playing:
            if st.session_state.frame_index < last:
                st.session_state.frame_index += 1
            else:
                st.session_state.playing = False
        controls = st.columns(5)
        controls[0].button('First', on_click=advance, args=(-last,), use_container_width=True)
        controls[1].button('Previous', on_click=advance, args=(-1,), use_container_width=True)
        if controls[2].button('Pause' if st.session_state.playing else 'Play', disabled=last==0, use_container_width=True):
            st.session_state.playing = not st.session_state.playing
            if st.session_state.playing and st.session_state.frame_index == last:
                st.session_state.frame_index = 0
        controls[3].button('Next', on_click=advance, args=(1,), use_container_width=True)
        controls[4].button('Last', on_click=advance, args=(last,), use_container_width=True)
        if last:
            st.slider('Timeline (frame)', 0, last, key='frame_index', on_change=lambda: st.session_state.update(playing=False))
        index = st.session_state.frame_index
        st.subheader(f'Time: {positions.time.iloc[index]} ticks')
        st.plotly_chart(elevator_figure(positions, cars, floors, index), use_container_width=True, config={'displayModeBar': False})
        st.dataframe(positions.loc[[index], cars], hide_index=True, use_container_width=True)

    playback()

with comparison:
    rows = []
    for label, (_, s, _) in results.items():
        rows.append({'Dispatcher': label, 'Passengers': s.get('passenger_count'),
                     'Average wait': s.get('wait_time', {}).get('avg'), 'Maximum wait': s.get('wait_time', {}).get('max'),
                     'Average journey': s.get('total_time', {}).get('avg'), 'Maximum journey': s.get('total_time', {}).get('max'),
                     'Completion ticks': s.get('simulation_ticks')})
    table = pd.DataFrame(rows).set_index('Dispatcher')
    st.caption('Recorded runs; compare only outputs generated with identical requests and building configuration.')
    st.dataframe(table, use_container_width=True)
    left,right = st.columns(2)
    with left:
        st.subheader('Waiting time (ticks)')
        st.bar_chart(table[['Average wait', 'Maximum wait']])
    with right:
        st.subheader('Journey time (ticks)')
        st.bar_chart(table[['Average journey', 'Maximum journey']])
    st.subheader('Completion ticks')
    st.bar_chart(table[['Completion ticks']])
