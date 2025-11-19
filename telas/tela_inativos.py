from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (QTableView, QVBoxLayout, QPushButton, QMessageBox, QHeaderView)
from banco_de_dados import Material
from database_config import session_scope
from telas.tela_base import TelaBaseComESC
from telas.material_table_model import MaterialTableModel


class TelaMostrarMateriaisInativos(TelaBaseComESC):
    material_reativado = pyqtSignal()
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.showMaximized()

    def init_ui(self):
        layout = QVBoxLayout()

        self.table_view = QTableView()
        with session_scope() as session:
            materials = session.query(Material).filter(Material.ativo == False).all()
            self.materials = [
                {
                    'id': m.id,
                    'nome': m.nome,
                    'descricao': m.descricao,
                    'tipo': m.tipo,
                    'ativo': m.ativo
                } for m in materials
            ]
        self.model = MaterialTableModel(self.materials)
        self.table_view.setModel(self.model)

        self.table_view.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_view.horizontalHeader().setSectionResizeMode(True)
        self.table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)  # ID

        layout.addWidget(self.table_view)

        self.reativar_button = QPushButton('Reativar Material')
        self.reativar_button.clicked.connect(self.reativar_material)
        layout.addWidget(self.reativar_button)

        self.setLayout(layout)
        self.setWindowTitle('Materiais Inativos')
        self.setGeometry(100, 100, 800, 600)

    def reativar_material(self):
        index = self.table_view.currentIndex()
        if index.isValid():
            material_dict = self.model.materials[index.row()]
            material_id = material_dict['id']
            with session_scope() as session:
                material = session.query(Material).get(material_id)
                if material:
                    reply = QMessageBox.question(self, 'Confirmação de Reativação',
                                                 f'Tem certeza de que deseja reativar o material "{material_dict["nome"]}"?',
                                                 QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                    if reply == QMessageBox.Yes:
                        try:
                            material.ativo = True
                            session.commit()
                            self.model.removeRow(index.row())
                            QMessageBox.information(self, 'Sucesso', 'Material reativado com sucesso!')
                            self.material_reativado.emit()  # Emit the signal
                        except Exception as e:
                            session.rollback()
                            QMessageBox.critical(self, 'Erro', f'Erro ao reativar o material: {str(e)}')
                else:
                    QMessageBox.warning(self, 'Erro', 'Material não encontrado!')
        else:
            QMessageBox.warning(self, 'Erro', 'Nenhum material selecionado!')