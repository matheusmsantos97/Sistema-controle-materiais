from PyQt5.QtCore import QAbstractTableModel, Qt, QModelIndex


class MaterialTableModel(QAbstractTableModel):
    def __init__(self, materials, parent=None):
        super().__init__(parent)
        self.materials = materials

    def rowCount(self, parent=QModelIndex()):
        return len(self.materials)

    def columnCount(self, parent=QModelIndex()):
        return 5  # ID, Nome, Descrição, Tipo, Status

    def data(self, index, role):
        if not index.isValid():
            return None

        if role == Qt.DisplayRole:
            material = self.materials[index.row()]
            column = index.column()

            if column == 0:
                return str(material['id'])
            elif column == 1:
                return material['nome']
            elif column == 2:
                return material['descricao']
            elif column == 3:
                return material['tipo']
            elif column == 4:
                return "Ativo" if material['ativo'] else "Inativo"

        return None

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            headers = ['ID', 'Nome', 'Descrição', 'Tipo', 'Status']
            return headers[section]
        return None

    def removeRow(self, row, parent=QModelIndex()):
        self.beginRemoveRows(parent, row, row)
        del self.materials[row]
        self.endRemoveRows()
        return True

    def update_data(self, materials):
        self.beginResetModel()
        self.materials = materials
        self.endResetModel()