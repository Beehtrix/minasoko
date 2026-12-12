"""
Cabaça vazia: a mesma cabaça de build-item-gourd.py, sem a rolha na boca (aberta e escura por
dentro) e com a rolha pendurada pelo cordão, na frente da bola de baixo. A construção toda fica no
script da cheia; este só liga a versão vazia (GOURD_EMPTY) e o executa.

No jogo: em pé no chão; na mão, a Nagi a segura pela cintura, como a cheia.

Rodar:  npm run assets:build -- item-gourd-empty
Gera:   o modelo, o ícone e a prévia do item (ver tools/blender/lib/item.py)
"""
import os
import runpy

runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build-item-gourd.py'),
               init_globals={'GOURD_EMPTY': True}, run_name='__main__')
