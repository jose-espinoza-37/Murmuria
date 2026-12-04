"""Punto de entrada:  python main.py [--rol A|B] [--bot azar|heur] [--seed N]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
from ui.app import main

if __name__ == "__main__":
    main()
