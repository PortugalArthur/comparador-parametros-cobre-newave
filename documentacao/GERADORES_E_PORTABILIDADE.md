# Geradores incorporados e execução em outro computador

Atualização de 11/11/2026. Os geradores são cópias locais das rotinas do
AVALIADOR_VAZOES_HTML. Seus imports apontam para módulos deste projeto; não
há procura da pasta do avaliador nem importação por um caminho externo.

## Três atalhos

1. **GERAR_PARQUET_NOVO_MODELO.bat**: solicita a raiz do deck COBRE e a saída
   extraída do mesmo estudo, que contém `simulation` e `stochastic`.
2. **GERAR_PARQUET_NEWAVE.bat**: solicita a pasta QINCR, o `parpvaz.dat` do
   mesmo caso e o deck COBRE usado como cadastro/calendário de referência.
3. **EXECUTAR_COMPARADOR.bat**: solicita os Parquets enriquecidos e o deck
   correspondente, mantendo os modos Novo modelo × NEWAVE e Novo modelo × Novo modelo.

O Parquet do novo modelo fica em
`parquet gerado novo modelo/inflows_with_lags.parquet`; o do NEWAVE fica em
`parquet gerado newave/inflows_newave.parquet`. O HTML fica em `relatorios/`.
Se gerar várias versões do COBRE, guarde uma cópia do primeiro Parquet com
outro nome antes de gerar a próxima versão nesse mesmo destino.

## Entradas do novo modelo

O deck deve conter `config.json`, `stages.json` e `system/hydros.json`.
A saída extraída deve conter:

- `simulation/hydros/scenario_id=.../data.parquet`;
- `stochastic/inflow_ar_coefficients.parquet`;
- `stochastic/fitting_report.json`;
- `stochastic/inflow_annual_component.parquet`;
- `stochastic/inflow_seasonal_stats.parquet`.

Os coeficientes vêm do Parquet de AR e são conferidos com as listas mensais
`coefficients` do relatório JSON. A ordem é o maior lag ativo confirmado;
`selected_order` não substitui a ordem final daquele mês. Médias, desvios e
coeficiente anual são copiados das saídas estocásticas. Lags inativos são
nulos, enquanto zeros ativos permanecem zeros. A rotina não refaz o ajuste
nem recalcula parâmetros com base nos cenários.

## Entradas do NEWAVE

A pasta QINCR deve conter diretamente `qincruhNNN.out`. O `parpvaz.dat`
fornece os parâmetros normalizados da configuração final suportada. O deck
COBRE fornece os IDs por nome e as datas por estágio. Os arquivos auxiliares
NEWAVE encontrados ao lado do PARPVAZ continuam sendo conferidos pela rotina
original. Nomes ou calendários incompatíveis interrompem a geração.

## Pacote portátil

Distribuição destinada a **Windows x64**. Extraia todo o ZIP antes de abrir
um `.bat`; não execute diretamente dentro do compactador. A pasta `_python`
deve permanecer ao lado dos três atalhos. Pode mover o conjunto para outra
pasta, inclusive com espaços no nome.

O pacote leva um Python completo com Tcl/Tk, DLLs e biblioteca padrão,
além de PyArrow, DuckDB, NumPy e Polars. A preparação inclui a opção de
compatibilidade de CPU do Polars. Os atalhos dão preferência ao Python do
pacote. O arquivo `._pth` do runtime isola a busca de módulos das instalações
de Python do computador de destino.

Não é preciso Python instalado, pip, privilégio de administrador ou internet
para executar o pacote completo. A pasta de trabalho precisa permitir a
gravação dos Parquets, do HTML e das preferências. Entradas de estudos e
preferências da máquina de preparação não são incluídas.

Em uma cópia somente do código-fonte, sem `_python`, os atalhos procuram
Python 3.10+ de 64 bits em `.venv`, no PATH, no launcher `py` e no registro do Windows.
Essa modalidade precisa de Tcl/Tk e pip; bibliotecas ausentes são instaladas
localmente em `.python_packages/`, com internet na primeira preparação.

## Preparar uma nova distribuição

Na máquina de preparação, com Python completo Windows x64, Tcl/Tk e pip:

```powershell
python -m infraestrutura.empacotar_portatil
```

O comando cria uma pasta nova em `outputs/distribuicao/DATA_HORA/`, verifica
os três atalhos com o PATH restrito, a abertura do Tk e o fluxo dos
dois geradores até o relatório HTML no ambiente isolado. Depois grava
`COMPARADOR_PORTATIL_WINDOWS_64.zip`, um arquivo de checksum e
`VERSOES_PORTATIL.json` com as versões efetivamente incluídas. A preparação
precisa de internet para baixar as bibliotecas; o destino não precisa.

O empacotador usa o Git para arquivar os arquivos do commit, a biblioteca
padrão e o pip do Python. O workflow monta e publica o pacote nas releases
do GitHub. O arquivo `VERSAO` identifica a versão da distribuição.
Não inclui `.git`, dados de estudos, relatórios antigos, ambientes locais do
usuário nem os contextos privados de retomada. O runtime e os ZIPs são
artefatos locais ignorados pelo Git. As dependências conservam seus arquivos
de licença; a licença do Python acompanha o runtime.
