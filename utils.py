"""Análises de IA e geração de gráficos para o painel do professor."""
import uuid
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.cluster import KMeans
from sklearn.linear_model import LinearRegression

IMAGES_DIR = Path(__file__).resolve().parent / "static" / "images"


def _plot_filename(prefix: str) -> str:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    return f"{prefix}_{uuid.uuid4().hex[:10]}.png"


def classificar_aluno(notas) -> str:
    media_nota = np.mean(notas) if notas else 0
    if media_nota < 5:
        return "Baixas Notas"
    if media_nota < 7:
        return "Notas Médias"
    return "Altas Notas"


def kmeans_clustering(alunos_data):
    notas = np.array(
        [float(nota) for _, _, nota, _, _, _ in alunos_data if isinstance(nota, (int, float))]
    ).reshape(-1, 1)

    if notas.size == 0:
        return None, None, None

    num_clusters = min(3, len(notas), len(set(notas.flatten())))
    if num_clusters < 1:
        return None, None, None

    kmeans = KMeans(n_clusters=num_clusters, random_state=0, n_init=10)
    labels = kmeans.fit_predict(notas)
    return notas, labels, kmeans.cluster_centers_


def generate_cluster_plot(X, labels, centroids, alunos_data):
    plt.figure(figsize=(14, 10))
    cursos_modulos = defaultdict(list)
    for aluno in alunos_data:
        if len(aluno) < 6:
            continue
        curso, modulo = aluno[5], aluno[4]
        if modulo not in cursos_modulos[curso]:
            cursos_modulos[curso].append(modulo)

    cursos_modulos_indices = {}
    index = 0
    for curso, modulos in sorted(cursos_modulos.items()):
        for modulo in sorted(modulos):
            cursos_modulos_indices[(curso, modulo)] = index
            index += 1

    unique_alunos = sorted({aluno[1] for aluno in alunos_data})
    colors = plt.cm.viridis(np.linspace(0, 1, max(len(unique_alunos), 1)))
    aluno_colors = {nome: colors[i] for i, nome in enumerate(unique_alunos)}
    rng = np.random.default_rng(42)

    for aluno in alunos_data:
        if len(aluno) < 6 or aluno[2] is None:
            continue
        nome, nota, modulo, curso = aluno[1], aluno[2], aluno[4], aluno[5]
        y_pos = cursos_modulos_indices[(curso, modulo)]
        y_pos += rng.uniform(-0.1, 0.1)
        plt.scatter(
            float(nota), y_pos, color=aluno_colors[nome], marker="o",
            edgecolor="k", s=100, alpha=0.7,
        )

    for aluno, color in aluno_colors.items():
        plt.scatter([], [], color=color, label=aluno, marker="o", s=100)

    plt.legend(title="Alunos", loc="upper right", bbox_to_anchor=(1.12, 1))
    plt.title("Notas dos Alunos por Curso e Módulo")
    plt.xlabel("Notas")
    plt.ylabel("Cursos e Módulos")
    y_labels = [f"{curso} - {modulo}" for curso, modulo in sorted(cursos_modulos_indices)]
    plt.yticks(range(len(y_labels)), y_labels)
    plt.xlim(0, 11)
    plt.grid(True, linestyle="--", linewidth=0.5)

    filename = _plot_filename("cluster_plot")
    plt.savefig(IMAGES_DIR / filename, bbox_inches="tight")
    plt.close()
    return filename


def generate_student_performance_plot(alunos_data):
    if not alunos_data or not isinstance(alunos_data, list):
        raise ValueError("alunos_data deve ser uma lista.")

    notas_por_aluno = defaultdict(float)
    contagem_por_aluno = defaultdict(int)
    for aluno in alunos_data:
        nota, nome = aluno[2], aluno[1]
        if nota is None:
            continue
        nota = float(nota)
        notas_por_aluno[nome] += nota
        contagem_por_aluno[nome] += 1

    if not notas_por_aluno:
        raise ValueError("Não há notas válidas para gerar o gráfico.")

    alunos_nomes = list(notas_por_aluno)
    alunos_notas = [notas_por_aluno[nome] / contagem_por_aluno[nome] for nome in alunos_nomes]
    alunos_data_sorted = sorted(zip(alunos_nomes, alunos_notas), key=lambda x: x[1], reverse=True)
    alunos_nomes_sorted, alunos_notas_sorted = zip(*alunos_data_sorted)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(alunos_nomes_sorted, alunos_notas_sorted, color="#5b5bd6")
    ax.set_xlabel("Notas (Média)")
    ax.set_ylabel("Alunos")
    ax.set_title("Desempenho dos Alunos (Média das Notas)")
    for index, value in enumerate(alunos_notas_sorted):
        ax.text(value, index, f" {value:.2f}", va="center")

    filename = _plot_filename("performance_alunos")
    fig.tight_layout()
    plt.savefig(IMAGES_DIR / filename)
    plt.close()
    return filename


def generate_performance_plot(alunos_data, previsoes):
    plt.figure(figsize=(10, 6))
    cores = plt.cm.viridis(np.linspace(0, 1, max(len(alunos_data), 1)))
    max_aulas = 0

    for i, (nome, dados) in enumerate(alunos_data.items()):
        notas = [entry["nota"] if entry["nota"] is not None else 0 for entry in dados["historico"]]
        max_aulas = max(max_aulas, len(notas))
        cor_aluno = cores[i]
        plt.plot(notas, color=cor_aluno, marker="o", label=f"{nome} (Real)", alpha=0.7)

        if nome in previsoes:
            plt.scatter(
                len(notas), previsoes[nome]["proxima_nota"], color=cor_aluno,
                marker="x", s=100, label=f"{nome} (Previsto)", alpha=1,
            )

    plt.title("Desempenho dos Alunos: Notas Históricas e Previstas")
    plt.xlabel("Respostas")
    plt.ylabel("Notas")
    plt.xticks(range(max_aulas + 1))
    plt.xlim(-0.5, max_aulas + 0.5)
    plt.ylim(0, 10.5)
    plt.legend()
    plt.grid()

    filename = _plot_filename("performance_plot")
    plt.savefig(IMAGES_DIR / filename)
    plt.close()
    return filename


def prever_notas(alunos_data):
    previsoes = {}

    for nome, dados in alunos_data.items():
        historico_progresso = [entry["progresso"] for entry in dados["historico"]]
        historico_notas = [entry["nota"] for entry in dados["historico"]]

        if len(historico_progresso) >= 3 and len(set(historico_progresso)) > 1:
            X_hist = np.array(historico_progresso).reshape(-1, 1)
            y_notas = np.array(historico_notas)

            modelo_notas = LinearRegression().fit(X_hist, y_notas)
            modelo_progresso = LinearRegression().fit(X_hist, np.array(historico_progresso))

            proximo_progresso = historico_progresso[-1] + 1
            proxima_nota = float(modelo_notas.predict(np.array([[proximo_progresso]]))[0])
            proxima_nota = max(0.0, min(10.0, proxima_nota))

            previsoes[nome] = {
                "proxima_nota": proxima_nota,
                "proximo_progresso": proximo_progresso,
                "decaimento_nota": modelo_notas.coef_[0] < 0,
                "decaimento_progresso": modelo_progresso.coef_[0] < 0,
            }
        else:
            previsoes[nome] = {
                "proxima_nota": float(np.mean(historico_notas)) if historico_notas else 0,
                "proximo_progresso": (historico_progresso[-1] + 1) if historico_progresso else 1,
                "decaimento_nota": False,
                "decaimento_progresso": False,
            }

    return previsoes


def generate_performance_by_module_plot(alunos_data):
    if not alunos_data or not isinstance(alunos_data, list):
        raise ValueError("alunos_data deve ser uma lista.")

    notas_por_curso_modulo = defaultdict(list)
    for aluno in alunos_data:
        nome, nota, curso, modulo = aluno[1], aluno[2], aluno[4], aluno[5]
        if nota is None:
            continue
        try:
            nota = float(nota)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"A nota '{nota}' do aluno '{nome}' não é válida.") from exc
        notas_por_curso_modulo[(curso, modulo)].append(nota)

    if not notas_por_curso_modulo:
        raise ValueError("Não há notas válidas para gerar o gráfico.")

    medias = {
        chave: float(np.mean(notas)) for chave, notas in notas_por_curso_modulo.items()
    }
    rotulos = [f"{curso} - {modulo}" for curso, modulo in medias]
    valores = list(medias.values())

    fig, ax = plt.subplots(figsize=(14, 9))
    ax.barh(rotulos, valores, color="#06b6d4")
    ax.set_xlabel("Média das Notas")
    ax.set_ylabel("Cursos e Módulos")
    ax.set_title("Desempenho dos Alunos por Curso e Módulo")
    for index, value in enumerate(valores):
        ax.text(value, index, f" {value:.2f}", va="center")
    fig.subplots_adjust(left=0.25)

    filename = _plot_filename("performance_modulo")
    plt.savefig(IMAGES_DIR / filename)
    plt.close()
    return filename
