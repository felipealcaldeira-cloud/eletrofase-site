# Site da Eletro Fase

- `site/`: o site publicado (Cloudflare Pages, pasta de saída `site`, sem comando de build).
- `gerador/`: scripts que montam o site a partir dos dados do Syslink (`build.py`), dados da loja (`config.py`) e o robô de conferência (`crawl.py`).

Para atualizar preços: gerar de novo com `python3 gerador/build.py <dados> site`, conferir com `crawl.py` e enviar para este repositório. O Cloudflare publica sozinho.
