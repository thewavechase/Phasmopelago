"""Emit real backend snapshots for the dependency-free JavaScript UI test."""
import asyncio
import json
from scripts.standalone_import import load_pure_module

J = load_pure_module('journal.session')
S = load_pure_module('journal.server')
Y = load_pure_module('journal.yaml_editor')

async def main():
    journal = J.Journal()
    offline = journal.snapshot()
    await journal.demo()
    demo=journal.snapshot()
    await journal.demo('maps',19)
    maps=journal.snapshot()
    print(json.dumps({'offline':offline,'demo':demo,'maps':maps,
                      'options':{'schema':S.OPTIONS,'defaults':Y.defaults()}}))

if __name__ == '__main__':
    asyncio.run(main())
