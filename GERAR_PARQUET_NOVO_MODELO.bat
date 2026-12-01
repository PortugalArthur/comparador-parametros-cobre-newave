@echo off
setlocal EnableExtensions DisableDelayedExpansion
"%~dp0infraestrutura\iniciar_comparador.bat" geradores.consolidar_vazoes_incrementais_e_lags %*
