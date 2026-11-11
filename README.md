# 🏛️ Sistema de Controle de Materiais - TJ-RJ

Sistema completo de gestão de materiais desenvolvido para o Departamento Técnico de Segurança Eletrônica (DETEL) do Tribunal de Justiça do Rio de Janeiro.

## 📋 Sobre o Projeto

Sistema desktop desenvolvido em Python para controle completo de estoque, requisições, entradas e devoluções de materiais, com geração automática de relatórios e backup integrado com Google Drive.

### ✨ Principais Funcionalidades

- **Gestão de Estoque**: Controle completo de materiais com rastreamento de quantidade, unidade de medida e status
- **Requisições**: Sistema de solicitação de materiais por técnicos com ordem de serviço
- **Entradas de Produtos**: Registro de entrada de materiais com notas fiscais e documentação
- **Devoluções**: Controle de materiais devolvidos com motivo e rastreabilidade
- **Gestão de Usuários**: Sistema de autenticação com diferentes níveis de acesso (Admin, Supervisor, Técnico)
- **Relatórios em PDF**: Geração automática de relatórios detalhados
- **Backup Automático**: Sistema de backup integrado com Google Drive API
- **Movimentação de Estoque**: Registro completo de todas as movimentações com justificativas

## 🚀 Tecnologias Utilizadas

- **Python 3.12+**
- **PyQt6** - Interface gráfica moderna e responsiva
- **PostgreSQL** - Banco de dados relacional
- **SQLAlchemy** - ORM para manipulação do banco de dados
- **ReportLab** - Geração de relatórios em PDF
- **Google Drive API** - Backup automático na nuvem
- **Alembic** - Gerenciamento de migrações de banco de dados
- **bcrypt** - Criptografia de senhas

## 📦 Instalação

### Pré-requisitos

- Python 3.12 ou superior
- PostgreSQL 12 ou superior
- Git

### Passo a Passo

1. **Clone o repositório**
```bash
git clone https://github.com/matheusmsantos97/Sistema-controle-materiais.git
cd Sistema-controle-materiais
```

2. **Crie e ative o ambiente virtual**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. **Instale as dependências**
```bash
pip install -r requirements.txt
```

4. **Configure o banco de dados PostgreSQL**
```sql
CREATE DATABASE Materiais;
```

5. **Configure as variáveis de ambiente**
```bash
# Copie o arquivo de exemplo
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac

# Edite o arquivo .env com suas credenciais
```

Exemplo do arquivo `.env`:
```env
DB_USER=postgres
DB_PASSWORD=sua_senha
DB_HOST=localhost
DB_NAME=Materiais
```

6. **Configure o IP do servidor**
```bash
# Copie o arquivo de exemplo
copy config.ini.example config.ini  # Windows
cp config.ini.example config.ini    # Linux/Mac
```

7. **Inicialize o banco de dados**
```bash
python db_init.py
```

8. **Execute o sistema**
```bash
python main.py
```

## 🗄️ Estrutura do Banco de Dados

O sistema utiliza as seguintes tabelas principais:

- `usuarios` - Gestão de usuários e permissões
- `materiais` - Cadastro de materiais
- `estoques` - Controle de quantidade em estoque
- `tecnicos` - Cadastro de técnicos
- `requisicoes` - Solicitações de materiais
- `entradas_produtos` - Registro de entradas
- `devolucoes` - Registro de devoluções
- `movimentacao_estoque` - Histórico de movimentações
- `pdf_arquivos` - Armazenamento de documentos PDF

## 👥 Níveis de Acesso

### Administrador
- Acesso completo ao sistema
- Gerenciamento de usuários
- Configurações avançadas
- Acesso a todos os relatórios

### Supervisor
- Aprovação de requisições
- Visualização de relatórios gerenciais
- Gestão de estoque

### Técnico
- Criação de requisições
- Visualização do próprio histórico
- Consulta de materiais disponíveis

## 📊 Funcionalidades Detalhadas

### Gestão de Materiais
- Cadastro completo com código único
- Categorização por tipo
- Controle de unidade de medida
- Status de ativo/inativo

### Sistema de Requisições
- Vinculação com ordem de serviço
- Rastreamento por técnico
- Controle de status (Aberta/Fechada)
- Histórico completo

### Relatórios
- Relatório de estoque atual
- Relatório de movimentações
- Relatório de requisições por período
- Relatório de técnicos
- Exportação em PDF

### Backup Automático
- Backup automático no Google Drive
- Agendamento via Windows Task Scheduler
- Compactação de dados
- Histórico de backups

## 🔧 Configuração Avançada

### Backup Automático com Google Drive

1. Configure as credenciais da API do Google Drive
2. Execute o agendamento:
```bash
agendar_backup_windows.bat
```

### Migrações de Banco de Dados

Para criar uma nova migração:
```bash
alembic revision --autogenerate -m "Descrição da mudança"
alembic upgrade head
```

## 🛠️ Desenvolvimento

### Estrutura de Pastas

```
controle-materiais-tjrj/
├── telas/              # Arquivos de interface PyQt6
├── imagens/            # Recursos visuais
├── alembic/            # Migrações de banco de dados
├── logs/               # Logs do sistema (não versionado)
├── backups/            # Backups locais (não versionado)
├── pdfs/               # PDFs gerados (não versionado)
├── main.py             # Arquivo principal
├── banco_de_dados.py   # Modelos do banco de dados
├── database_config.py  # Configuração do SQLAlchemy
├── requirements.txt    # Dependências do projeto
└── README.md           # Este arquivo
```

### Contribuindo

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/NovaFuncionalidade`)
3. Commit suas mudanças (`git commit -m 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/NovaFuncionalidade`)
5. Abra um Pull Request

## 🐛 Solução de Problemas

### Erro de conexão com o banco de dados
- Verifique se o PostgreSQL está rodando
- Confirme as credenciais no arquivo `.env`
- Verifique o IP do servidor no `config.ini`

### Erro ao gerar PDF
- Certifique-se de que a pasta `pdfs/` existe
- Verifique as permissões de escrita

### Erro no backup automático
- Verifique as credenciais do Google Drive API
- Confirme que a pasta `backups/` existe

## 📝 Licença

Este projeto foi desenvolvido para uso interno do TJ-RJ.

## 👨‍💻 Autor

**Matheus** - Técnico de Dados em Telecomunicações - DETEL/TJ-RJ
- Estudante de Ciência da Computação (7º semestre)
- Desenvolvedor do sistema

## 📧 Contato

Para dúvidas ou sugestões sobre o sistema, entre em contato com o email matheus22mths@gmail.com

---

**Nota**: Este é um sistema em produção utilizado pelo almoxarifado do DETEL do Tribunal de Justiça do Rio de Janeiro. Qualquer modificação deve ser testada em ambiente de desenvolvimento antes de ser aplicada em produção.
