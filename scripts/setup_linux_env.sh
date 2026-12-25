#!/usr/bin/env bash
# ==============================================================================
# setup_linux_env.sh
# Script para instalação automatizada de dependências do TCC no Linux (Pop!_OS / Ubuntu)
# Configura: Python uv/venv, pacotes APT (LaTeX TeX Live, Gmsh; CalculiX opcional)
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

echo "=================================================================="
echo " Setup Oficial da Stack Open Source e Ambiente de Pesquisa (Linux)"
echo " Projeto: CubeSat 1U - Otimização Estrutural com Metamateriais"
echo "=================================================================="

# 1. Instalação de pacotes do sistema operacional via APT
echo ""
echo ">>> [Passo 1/4] Instalando dependências de sistema via APT..."
echo "Será solicitada sua senha de sudo para a instalação dos pacotes:"

sudo apt-get update
sudo apt-get install -y \
    python3.12-venv \
    python3-pip \
    build-essential \
    gmsh \
    texlive-latex-base \
    texlive-latex-recommended \
    texlive-latex-extra \
    texlive-science \
    texlive-publishers \
    texlive-lang-portuguese \
    texlive-fonts-recommended \
    cm-super

# Opcional (não usado nos resultados FUV v3.0):
# sudo apt-get install -y calculix-ccx

# 2. Configuração do ambiente virtual Python
echo ""
echo ">>> [Passo 2/4] Criando e configurando ambiente virtual Python (.venv)..."
cd "${ROOT_DIR}"
if [ -d ".venv" ]; then
    echo "Ambiente .venv já existente. Atualizando..."
else
    python3 -m venv .venv
    echo "Ambiente .venv criado com sucesso."
fi

# 3. Instalação das dependências Python via uv (fonte única: pyproject.toml + uv.lock)
echo ""
echo ">>> [Passo 3/4] Instalando pacotes Python científicos em .venv (uv sync --extra test)..."
if command -v uv >/dev/null 2>&1; then
    uv sync --frozen --extra test
else
    echo "ERRO: 'uv' não encontrado. Instale via https://docs.astral.sh/uv/ e rode: uv sync --frozen --extra test"
    exit 1
fi

# 4. Concessão de permissões de execução aos scripts
echo ""
echo ">>> [Passo 4/4] Ajustando permissões de execução nos scripts..."
chmod +x scripts/*.sh 2>/dev/null || true

echo ""
echo "=================================================================="
echo " Instalação concluída com sucesso!"
echo " Para ativar o ambiente virtual: source .venv/bin/activate"
echo " Para validar os artefatos FUV:  make check"
echo " Para compilar a monografia:     cd Entregas-finais/03-TCC-Graduacao-UESC && latexmk -pdf Main.tex"
echo "=================================================================="
