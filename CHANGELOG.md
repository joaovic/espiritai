# Changelog

## [0.1.3](https://github.com/joaovic/espiritai/compare/v0.1.2...v0.1.3) (2026-12-24)


### Features

* **cosmos:** diversifica planetas, ajusta fluxo de exilados e reativa narracao por padrao ([08f40a2](https://github.com/joaovic/espiritai/commit/08f40a2adcdc7d01d7615f0c4f822ab83f93a358))

## [0.1.2](https://github.com/joaovic/espiritai/compare/v0.1.1...v0.1.2) (2026-12-23)


### Features

* **conhecimento:** formaliza 6 proposicoes cosmologicas de nivel 1 ([46e8b09](https://github.com/joaovic/espiritai/commit/46e8b0963c3f5e381ba7e4199940ff907a53bbb1))
* **cosmos:** adiciona complemento de Laniakea e escala de proporcao nas legendas ([90b0fe6](https://github.com/joaovic/espiritai/commit/90b0fe6e0ddfb4396c24ed55afdd0e7449499e4b))
* **cosmos:** adiciona player de streaming local com legendas WebVTT ([de35a00](https://github.com/joaovic/espiritai/commit/de35a0024d78d113235410220b5c4df0672dd2ba))
* **cosmos:** adiciona roteiro canonico de 7 atos e pipeline de audio/legendas ([f7d46cb](https://github.com/joaovic/espiritai/commit/f7d46cb354ad1b136eb5c5cae56cb5cb9a35bec2))
* **cosmos:** implementa motor WebGL2 3D e controlador de audio ([94254e2](https://github.com/joaovic/espiritai/commit/94254e23da5e435660cdc53781f56caeb04b287a))
* **cosmos:** implementa renderizador deterministico WebGL2 MP4 multi-faixa ([61e76f1](https://github.com/joaovic/espiritai/commit/61e76f1568b387ca079a4be49663448e2813be82))
* **cosmos:** integra endpoints /api/cosmos/*, aba #cosmos e modo headless ([d69c189](https://github.com/joaovic/espiritai/commit/d69c189c2a519cc222251d6475c0258875f94111))


### Bug Fixes

* **cosmos:** aplica correcoes REV-001 a REV-008 da revisao r1 ([3325dd3](https://github.com/joaovic/espiritai/commit/3325dd3ec6483e06b343376ab109a0b50fd347f0))

## [0.1.1](https://github.com/joaovic/espiritai/compare/v0.1.0...v0.1.1) (2026-12-23)


### Features

* adiciona versionamento via release-please e exibe versão no popover ([6d95e46](https://github.com/joaovic/espiritai/commit/6d95e46be4f06b7fd4d37f1acbc877868a0ea778))
* ingere A Caminho da Luz (Nível 2) e cria teoremas condicionais T9–T11 ([520ad5b](https://github.com/joaovic/espiritai/commit/520ad5ba0088475041f8b23c293677145be033dd))


### Bug Fixes

* inicia app em branco e limpa resultados ao clicar em Limpar ([981022c](https://github.com/joaovic/espiritai/commit/981022c86b7a22117d83fffe3d607d2c8d82c9e5))

## 0.1.0 (2026-12-23)

### Features

* Base estruturada e compilada do acervo de Allan Kardec (Pentateuco, Obras Póstumas, O que é o Espiritismo e Revista Espírita 1858–1869) com citações literais auditáveis e 20 casos de verificação (V01–V20).
* Configuração de LLM por usuário (BYOK no `localStorage`) com precedência sobre `.env`, catálogo de provedores, busca dinâmica de modelos, teste de conexão e proteção anti-SSRF.
* Toggle de tema claro/escuro com persistência no `localStorage` e paleta adaptada para o grafo interativo.
* Esquema automatizado de versionamento de releases via Release Please.
