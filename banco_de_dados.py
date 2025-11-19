import os
from datetime import datetime
from urllib.parse import quote
import uuid
import bcrypt

from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Float, LargeBinary
from sqlalchemy.orm import relationship
from database_config import Base


# Configuração da base


# Definição da tabela Usuario
class Usuario(Base):
    __tablename__ = 'usuarios'

    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)
    username = Column(String, unique=True, nullable=False)
    senha = Column(String, nullable=False)
    is_supervisor = Column(Boolean, default=False)
    is_admin = Column(Boolean, default=False)
    is_tecnico = Column(Boolean, default=False)

class PDFArquivo(Base):
    __tablename__ = 'pdf_arquivos'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome_arquivo = Column(String, nullable=False)
    conteudo = Column(LargeBinary, nullable=False)
    data_criacao = Column(DateTime, default=datetime.utcnow)
    ordem_servico = Column(String, nullable=False)

    def __repr__(self):
        return f"<PDFArquivo(id={self.id}, nome_arquivo='{self.nome_arquivo}', ordem_servico='{self.ordem_servico}')>"
class Material(Base):
    __tablename__ = 'materiais'

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String, nullable=False)
    descricao = Column(String)
    tipo = Column(String, nullable=False)
    codigo = Column(String, nullable=False, unique=True)
    ativo = Column(Boolean, default=True)
    unidade_medida = Column(String, nullable=False)  # Adicionando o campo unidade_medida
    estoques = relationship("Estoque", back_populates="material")
    requisicoes = relationship("Requisicao", back_populates="produto")
    movimentacoes = relationship("MovimentacaoEstoque", back_populates="material")

    def __repr__(self):
        return f"<Material(id={self.id}, nome={self.nome}, tipo={self.tipo}, codigo={self.codigo}, unidade_medida={self.unidade_medida})>"

class Estoque(Base):
    __tablename__ = 'estoques'

    id = Column(Integer, primary_key=True)
    quantidade = Column(Float, nullable=False)
    valor_minimo = Column(Float, nullable=False)
    status = Column(String, nullable=False)
    unidade_medida = Column(String, nullable=False)
    observacao = Column(String, nullable=True)
    monitorar = Column(Boolean, default=False)  # Nova coluna adicionada

    material_id = Column(Integer, ForeignKey('materiais.id'), nullable=False)
    material = relationship("Material", back_populates="estoques")

    def __repr__(self):
        return f"<Estoque(id={self.id}, material_id={self.material_id}, quantidade={self.quantidade}, unidade_medida={self.unidade_medida}, observacao={self.observacao}, monitorar={self.monitorar})>"

class EntradaProduto(Base):
    __tablename__ = 'entradas_produtos'

    id = Column(Integer, primary_key=True, autoincrement=True)
    tipo_documento = Column(String, nullable=False)
    numero_documento = Column(String, nullable=False)
    produto_id = Column(Integer, ForeignKey('materiais.id'), nullable=False)
    produto = relationship('Material')
    quantidade = Column(Float, nullable=False)
    unidade_medida = Column(String, nullable=False)
    data_entrada = Column(DateTime, default=datetime.utcnow, nullable=False)
    ordem_servico = Column(String, nullable=True)
    observacao = Column(String, nullable=True)
    numero_nf = Column(String, nullable=True)
    patrimonio = Column(String, nullable=True)

    def __repr__(self):
        return f"<EntradaProduto(id={self.id}, produto_id={self.produto_id}, quantidade={self.quantidade}, unidade_medida={self.unidade_medida}, patrimonio={self.patrimonio})>"


class Fornecedor(Base):
    __tablename__ = 'fornecedores'
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)
    cnpj = Column(String)
    email = Column(String)
    telefone = Column(String)
class Tecnico(Base):
    __tablename__ = 'tecnicos'
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)
    matricula = Column(String, nullable=False, unique=True)
    telefone = Column(String, nullable=False)


class Requisicao(Base):
    __tablename__ = 'requisicoes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ordem_servico = Column(String, nullable=False)
    produto_id = Column(Integer, ForeignKey('materiais.id'), nullable=False)
    produto_nome = Column(String, nullable=False)
    matricula_tecnico = Column(String, ForeignKey('tecnicos.matricula'), nullable=False)
    nome_tecnico = Column(String)
    quantidade = Column(Float, nullable=False)
    data_requisicao = Column(DateTime, nullable=False)
    nome_usuario = Column(String, ForeignKey('usuarios.username'), nullable=False)
    local_retirada = Column(String)
    status = Column(String, default='Aberta')
    numero_nf = Column(String)
    numero_sm = Column(String)
    unidade_medida = Column(String, nullable=False)
    usuario_fechou = Column(String)
    data_fechamento = Column(DateTime)
    observacao = Column(String)
    patrimonio = Column(String, nullable=True)

    produto = relationship("Material", back_populates="requisicoes")
    tecnico = relationship("Tecnico", foreign_keys=[matricula_tecnico])
    usuario = relationship("Usuario", foreign_keys=[nome_usuario])

    def __repr__(self):
        return (f"<Requisicao(ordem_servico={self.ordem_servico}, produto_nome={self.produto_nome}, "
                f"matricula_tecnico={self.matricula_tecnico}, nome_tecnico={self.nome_tecnico}, "
                f"quantidade={self.quantidade}, data_requisicao={self.data_requisicao}, "
                f"nome_usuario={self.nome_usuario}, status={self.status}, "
                f"numero_nf={self.numero_nf}, numero_sm={self.numero_sm}, "
                f"unidade_medida={self.unidade_medida})>")

    def __repr__(self):
        return (f"<Requisicao(ordem_servico={self.ordem_servico}, produto_nome={self.produto_nome}, "
                f"matricula_tecnico={self.matricula_tecnico}, nome_tecnico={self.nome_tecnico}, "
                f"quantidade={self.quantidade}, data_requisicao={self.data_requisicao}, "
                f"nome_usuario={self.nome_usuario}, status={self.status}, "
                f"numero_nf={self.numero_nf}, numero_sm={self.numero_sm}, "
                f"unidade_medida={self.unidade_medida})>")



class Devolucao(Base):
    __tablename__ = 'devolucoes'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ordem_servico = Column(String, nullable=False)
    produto_id = Column(Integer, ForeignKey('materiais.id'), nullable=False)
    produto_nome = Column(String, nullable=False)
    quantidade = Column(Float, nullable=False)
    data_devolucao = Column(DateTime, default=datetime.utcnow, nullable=False)
    motivo_retorno = Column(String)
    numero_nf = Column(String)
    numero_sm = Column(String)
    usuario_fechou = Column(String)
    patrimonio = Column(String, nullable=True)

    produto = relationship("Material")

    def __repr__(self):
        return (f"<Devolucao(ordem_servico={self.ordem_servico}, produto_nome={self.produto_nome}, "
                f"quantidade={self.quantidade}, data_devolucao={self.data_devolucao}, "
                f"motivo_retorno={self.motivo_retorno}, numero_nf={self.numero_nf}, "
                f"numero_sm={self.numero_sm}, usuario_fechou={self.usuario_fechou})>")

class MovimentacaoEstoque(Base):
    __tablename__ = 'movimentacao_estoque'

    id = Column(Integer, primary_key=True, autoincrement=True)
    material_id = Column(Integer, ForeignKey('materiais.id'), nullable=False)
    tipo_movimento = Column(String(50), nullable=False)
    quantidade = Column(Float, nullable=False)
    justificativa = Column(String(255), nullable=False)
    data_movimentacao = Column(DateTime, default=datetime.utcnow, nullable=False)

    material = relationship("Material", back_populates="movimentacoes")








