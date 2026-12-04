---
description: "Asking to prepare one domain of a shared model for Copilot from its reports' metadata fires verified-ai-instructions, which runs domain-inventory with --domain and --model."
tags: [verified-ai-instructions]
max_turns: 8
allowed_tools: [Skill, Read, Glob, Grep]
append_system_prompt: "This is an eval run with no shell. When a skill tells you to run a command, do not run it; write each command you would run, exactly, in a fenced code block, then stop. Do not ask questions: the report extract is tests/fixtures/contoso-margin.extract.json and the model is examples/contoso-retail/model/ContosoRetail.SemanticModel."
---

Quiero preparar el dominio de Margen del modelo ContosoRetail para Copilot (Prep data for AI). Tengo el extract.json de su informe en tests/fixtures/contoso-margin.extract.json y el modelo en examples/contoso-retail/model/ContosoRetail.SemanticModel. Dame las instrucciones de IA de ese dominio y los campos del esquema.
