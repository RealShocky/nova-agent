import sys
import logging
from PyQt6.QtWidgets import QApplication
from .window import MainWindow
from .store_v2 import StoreV2
from .providers import ProviderManager

logging.basicConfig(filename='agent.log', level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    app = QApplication(sys.argv)
    
    app.setQuitOnLastWindowClosed(False)  # Prevent app from quitting when window is closed
    
    store = StoreV2()
    
    window = MainWindow(store)
    window.show()  # Just show normally, no maximize
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
