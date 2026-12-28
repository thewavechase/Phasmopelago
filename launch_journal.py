"""Standalone preview; does not install or modify an Archipelago world."""
import argparse
import asyncio
from scripts.standalone_import import load_pure_module

def main():
    parser=argparse.ArgumentParser(description='Phasmopelago Journal 2.0 development preview')
    parser.add_argument('--demo', action='store_true',help='Start with an interactive simulated room')
    parser.add_argument('--no-browser',action='store_true',help='Print local URL instead of opening a browser')
    args=parser.parse_args()
    module=load_pure_module('journal.server')
    try:
        asyncio.run(module.main_async(args.demo, not args.no_browser))
    except KeyboardInterrupt:
        print('\nJournal closed.')

if __name__=='__main__':
    main()
