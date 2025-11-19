import logging
from PyQt5 import QtWidgets, QtGui, QtCore
import bcrypt
from banco_de_dados import Usuario
from database_config import session_scope
from sessao_usuario import SessaoUsuario
from ip_config import get_server_ip, atualizar_ip_servidor


class TelaLogin(QtWidgets.QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Login')
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.init_ui()
        if not self.testar_conectividade_banco(get_server_ip()):
            QtWidgets.QMessageBox.warning(
                self,
                "Aviso",
                f"Não foi possível conectar ao servidor: {get_server_ip()}\n\n"
                "Configure o IP correto antes de tentar login."
            )
            self.configurar_ip()
        self.apply_styles()
        self.login_button.setDefault(True)
        self.username_line_edit.setFocus()
        self.user_full_name = ''
        self.login_success = False
        self.closing_login_window = False

    def init_ui(self):
        main_layout = QtWidgets.QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Container principal com efeito de sombra
        container = QtWidgets.QFrame(self)
        container.setObjectName("loginContainer")
        container_layout = QtWidgets.QVBoxLayout(container)

        # Header com botão fechar e configuração
        header_layout = QtWidgets.QHBoxLayout()
        
        # Botão de configuração de IP
        config_ip_button = QtWidgets.QPushButton('⚙', container)
        config_ip_button.setObjectName("configButton")
        config_ip_button.setToolTip("Configurar IP do Servidor")
        config_ip_button.clicked.connect(self.configurar_ip)
        header_layout.addWidget(config_ip_button)
        
        # Espaço expansível
        header_layout.addStretch()
        
        # Botão de fechar
        close_button = QtWidgets.QPushButton('×', container)
        close_button.setObjectName("closeButton")
        close_button.clicked.connect(self.close_login_window)
        header_layout.addWidget(close_button)
        
        container_layout.addLayout(header_layout)

        # Logo
        logo_label = QtWidgets.QLabel(container)
        logo_pixmap = QtGui.QPixmap("path_to_your_logo.png")
        logo_label.setPixmap(logo_pixmap.scaled(100, 100, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation))
        logo_label.setAlignment(QtCore.Qt.AlignCenter)
        container_layout.addWidget(logo_label)

        # Título
        title_label = QtWidgets.QLabel("Sistema de Controle de Material", container)
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        container_layout.addWidget(title_label)

        # Mostrar IP atual
        self.ip_status_label = QtWidgets.QLabel(f"Servidor: {get_server_ip()}", container)
        self.ip_status_label.setObjectName("ipStatusLabel")
        self.ip_status_label.setAlignment(QtCore.Qt.AlignCenter)
        container_layout.addWidget(self.ip_status_label)

        # Campos de entrada
        self.username_input_widget, self.username_line_edit = self.create_input_field("Nome de usuário", "user")
        self.password_input_widget, self.password_line_edit = self.create_input_field("Senha", "lock")
        self.password_line_edit.setEchoMode(QtWidgets.QLineEdit.Password)

        container_layout.addWidget(self.username_input_widget)
        container_layout.addWidget(self.password_input_widget)

        # Botão de login
        self.login_button = QtWidgets.QPushButton('Entrar', container)
        self.login_button.setObjectName("loginButton")
        self.login_button.clicked.connect(self.check_login)
        container_layout.addWidget(self.login_button)

        # Adicionar o container ao layout principal
        main_layout.addWidget(container, alignment=QtCore.Qt.AlignCenter)
        self.setLayout(main_layout)

    def create_input_field(self, placeholder, icon_name):
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        icon_label = QtWidgets.QLabel()
        icon_label.setPixmap(QtGui.QIcon(f":/{icon_name}.png").pixmap(24, 24))
        layout.addWidget(icon_label)

        line_edit = QtWidgets.QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        layout.addWidget(line_edit)

        return widget, line_edit

    def configurar_ip(self):
        """Abre diálogo para configurar IP do servidor"""
        dialog = ConfigIPDialog(self)
        # Conectar ao sinal de mudança de IP
        dialog.ip_changed.connect(self.resetar_tela_login)
        
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            # Atualizar o label com o novo IP
            self.ip_status_label.setText(f"Servidor: {get_server_ip()}")

    def resetar_tela_login(self):
        """Reseta os campos da tela de login e atualiza informações"""
        # Limpar campos
        self.username_line_edit.clear()
        self.password_line_edit.clear()
        
        # Atualizar IP no label
        self.ip_status_label.setText(f"Servidor: {get_server_ip()}")
        
        # Focar no campo de usuário
        self.username_line_edit.setFocus()
        
        # Feedback visual opcional
        self.ip_status_label.setStyleSheet("""
            color: #4caf50;
            font-size: 12px;
            margin-bottom: 20px;
            padding: 5px 10px;
            background-color: #e8f5e8;
            border-radius: 5px;
            border: 1px solid #4caf50;
        """)
        
        # Voltar ao estilo normal após 3 segundos
        QtCore.QTimer.singleShot(3000, self.restaurar_estilo_ip)

    def restaurar_estilo_ip(self):
        """Restaura o estilo normal do label de IP"""
        self.ip_status_label.setStyleSheet("""
            color: #666;
            font-size: 12px;
            margin-bottom: 20px;
            padding: 5px 10px;
            background-color: #f0f0f0;
            border-radius: 5px;
        """)

    def apply_styles(self):
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(0, 0, 0, 100);
            }
            #loginContainer {
                background-color: white;
                border-radius: 20px;
                padding: 40px;
                max-width: 400px;
            }
            #titleLabel {
                color: #333;
                font-size: 24px;
                font-weight: bold;
                margin: 20px 0;
            }
            #ipStatusLabel {
                color: #666;
                font-size: 12px;
                margin-bottom: 20px;
                padding: 5px 10px;
                background-color: #f0f0f0;
                border-radius: 5px;
            }
            QLineEdit {
                border: none;
                border-bottom: 2px solid #ddd;
                padding: 10px 5px;
                margin-bottom: 20px;
                font-size: 16px;
            }
            QLineEdit:focus {
                border-bottom: 2px solid #3498db;
            }
            #loginButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 12px;
                border-radius: 6px;
                font-size: 18px;
                font-weight: bold;
            }
            #loginButton:hover {
                background-color: #2980b9;
            }
            #closeButton, #configButton {
                background-color: transparent;
                color: #333;
                font-size: 20px;
                font-weight: bold;
                border: none;
                padding: 5px;
                border-radius: 3px;
                width: 30px;
                height: 30px;
            }
            #closeButton:hover {
                color: #e74c3c;
                background-color: rgba(231, 76, 60, 0.1);
            }
            #configButton:hover {
                color: #3498db;
                background-color: rgba(52, 152, 219, 0.1);
            }
        """)

    def mousePressEvent(self, event):
        self.oldPos = event.globalPos()

    def mouseMoveEvent(self, event):
        delta = QtCore.QPoint(event.globalPos() - self.oldPos)
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPos()

    def check_login(self):
        try:
            # Primeiro, testar conectividade com o banco
            ip_atual = get_server_ip()
            if not self.testar_conectividade_banco(ip_atual):
                # CORREÇÃO: MessageBox com estilo adequado e texto visível
                msg = QtWidgets.QMessageBox(self)
                msg.setWindowTitle("Erro de Conexão")
                msg.setIcon(QtWidgets.QMessageBox.Critical)
                msg.setText("Não foi possível conectar ao servidor de banco de dados.")
                msg.setInformativeText(f"Servidor: {ip_atual}\n\nDeseja configurar um novo IP?")
                msg.setStandardButtons(QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
                msg.setDefaultButton(QtWidgets.QMessageBox.Yes)
                
                # Estilo corrigido para garantir visibilidade
                msg.setStyleSheet("""
                    QMessageBox {
                        background-color: #ffffff;
                        font-family: 'Segoe UI', Arial, sans-serif;
                    }
                    QMessageBox QLabel {
                        color: #2c3e50;
                        font-size: 13px;
                        background-color: transparent;
                        padding: 5px;
                    }
                    QMessageBox QPushButton {
                        background-color: #3498db;
                        color: white;
                        border: none;
                        padding: 8px 20px;
                        border-radius: 4px;
                        font-size: 13px;
                        font-weight: 500;
                        min-width: 80px;
                    }
                    QMessageBox QPushButton:hover {
                        background-color: #2980b9;
                    }
                    QMessageBox QPushButton:pressed {
                        background-color: #21618c;
                    }
                """)
                
                reply = msg.exec_()
                
                if reply == QtWidgets.QMessageBox.Yes:
                    self.configurar_ip()
                return
            
            logging.debug("Tentativa de login iniciada")
            username = self.username_line_edit.text()
            password = self.password_line_edit.text()

            with session_scope() as session:
                user = session.query(Usuario).filter_by(username=username).first()
                if user and self.verify_password(password, user.senha):
                    logging.debug(f"Login bem-sucedido para o usuário: {username}")
                    self.is_admin = (username == 'admin')
                    self.is_supervisor = user.is_supervisor

                    SessaoUsuario.set_usuario(
                        username=username,
                        nome_completo=user.nome,
                        is_admin=self.is_admin,
                        is_supervisor=self.is_supervisor
                    )

                    logging.debug(f"Usuário definido na sessão: {user.nome}, Admin: {self.is_admin}, Supervisor: {self.is_supervisor}")
                    self.user_full_name = user.nome
                    self.login_success = True
                    self.accept()
                else:
                    logging.debug(f"Login falhou para o usuário: {username}")
                    msg = QtWidgets.QMessageBox()
                    msg.setIcon(QtWidgets.QMessageBox.Warning)
                    msg.setWindowTitle("Erro de Login")
                    msg.setText("Usuário ou senha incorretos.\nPor favor, tente novamente.")
                    msg.setStyleSheet("""
                        QMessageBox {
                            background-color: white;
                        }
                        QMessageBox QLabel {
                            color: #2c3e50;
                            background-color: transparent;
                        }
                        QPushButton {
                            background-color: #3498db;
                            color: white;
                            border: none;
                            padding: 5px 15px;
                            border-radius: 3px;
                        }
                        QPushButton:hover {
                            background-color: #2980b9;
                        }
                    """)
                    msg.exec_()
                    self.password_line_edit.clear()
                    self.password_line_edit.setFocus()

        except Exception as e:
            logging.error(f"Erro ao fazer login: {e}")
            QtWidgets.QMessageBox.critical(self, 'Erro', f'Ocorreu um erro ao fazer login: {e}')

    def testar_conectividade_banco(self, ip):
        """Testa conectividade com o banco durante o login"""
        try:
            # Se for localhost, tentar diretamente o session_scope do sistema
            if ip.lower() in ['localhost', '127.0.0.1']:
                try:
                    from sqlalchemy import text
                    with session_scope() as session:
                        session.execute(text("SELECT 1"))
                    return True
                except Exception as e:
                    logging.error(f"Erro ao conectar localhost via session_scope: {e}")
                    return False
            
            # Para IPs remotos, fazer teste direto
            from sqlalchemy import create_engine, text
            import os
            from urllib.parse import quote_plus
            
            usuario = os.getenv('DB_USER', '')
            senha = quote_plus(os.getenv('DB_PASSWORD', ''))
            nome_do_banco = os.getenv('DB_NAME', 'Materiais')
            
            test_url = f'postgresql://{usuario}:{senha}@{ip}:5432/{nome_do_banco}'
            
            engine = create_engine(
                test_url,
                pool_timeout=3,
                connect_args={"connect_timeout": 3}
            )
            
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            engine.dispose()
            return True
            
        except Exception as e:
            logging.error(f"Teste de conectividade no login falhou para {ip}: {e}")
            return False

    def get_logged_user_info(self):
        return self.user_full_name, self.is_admin

    def verify_password(self, password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))

    def get_user_full_name(self):
        return self.user_full_name

    def closeEvent(self, event):
        if self.closing_login_window or self.login_success:
            logging.debug("Janela de login fechando")
            event.accept()
        else:
            logging.debug("Tentativa de fechamento da janela bloqueada")
            event.ignore()

    def close_login_window(self):
        self.closing_login_window = True
        self.reject()


class ConfigIPDialog(QtWidgets.QDialog):
    """Diálogo para configurar IP do servidor - CORRIGIDO"""
    ip_changed = QtCore.pyqtSignal()  # Sinal para indicar mudança de IP
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurar IP do Servidor")
        # CORREÇÃO: Dimensões ajustadas para caber todo o conteúdo
        self.setMinimumSize(500, 520)
        self.resize(500, 520)
        self.setModal(True)
        self.setWindowFlags(QtCore.Qt.Dialog | QtCore.Qt.WindowTitleHint | QtCore.Qt.WindowCloseButtonHint)
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        # Layout principal com scroll para garantir que tudo seja visível
        scroll = QtWidgets.QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        
        # Widget container para o scroll
        container = QtWidgets.QWidget()
        scroll.setWidget(container)
        
        # Layout do container
        main_layout = QtWidgets.QVBoxLayout(container)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(25, 25, 25, 25)

        # Título com ícone
        title_layout = QtWidgets.QHBoxLayout()
        title_icon = QtWidgets.QLabel("🌐")
        title_icon.setObjectName("titleIcon")
        title_text = QtWidgets.QLabel("Configuração do Servidor")
        title_text.setObjectName("dialogTitle")
        title_layout.addWidget(title_icon)
        title_layout.addWidget(title_text)
        title_layout.addStretch()
        main_layout.addLayout(title_layout)

        # Separador
        line = QtWidgets.QFrame()
        line.setFrameShape(QtWidgets.QFrame.HLine)
        line.setFrameShadow(QtWidgets.QFrame.Sunken)
        line.setObjectName("separator")
        main_layout.addWidget(line)

        # Card com IP atual
        ip_atual = get_server_ip()
        current_card = QtWidgets.QFrame()
        current_card.setObjectName("currentCard")
        current_layout = QtWidgets.QVBoxLayout(current_card)
        current_layout.setContentsMargins(15, 12, 15, 12)
        
        current_title = QtWidgets.QLabel("Servidor Atual")
        current_title.setObjectName("cardTitle")
        current_ip = QtWidgets.QLabel(ip_atual)
        current_ip.setObjectName("currentIPValue")
        
        current_layout.addWidget(current_title)
        current_layout.addWidget(current_ip)
        main_layout.addWidget(current_card)

        # Campo para novo IP
        input_label = QtWidgets.QLabel("Novo endereço do servidor:")
        input_label.setObjectName("inputLabel")
        main_layout.addWidget(input_label)

        self.ip_input = QtWidgets.QLineEdit()
        self.ip_input.setText(ip_atual)
        self.ip_input.setPlaceholderText("Digite o IP do servidor (ex: 10.1.4.10)")
        self.ip_input.setObjectName("ipInput")
        main_layout.addWidget(self.ip_input)

        # Frame para botões de preset
        presets_frame = QtWidgets.QGroupBox("Opções rápidas:")
        presets_frame.setObjectName("presetsFrame")
        presets_layout = QtWidgets.QVBoxLayout(presets_frame)
        presets_layout.setSpacing(10)
        presets_layout.setContentsMargins(15, 20, 15, 15)
        
        # Botões em layout vertical para melhor visualização
        btn_rede_10 = QtWidgets.QPushButton("Rede 10.1.4.10")
        btn_rede_10.setObjectName("presetButton")
        btn_rede_10.clicked.connect(lambda: self.ip_input.setText("10.1.4.10"))
        
        btn_rede_192 = QtWidgets.QPushButton("Rede 192.168.1.100")
        btn_rede_192.setObjectName("presetButton")
        btn_rede_192.clicked.connect(lambda: self.ip_input.setText("192.168.1.100"))
        
        btn_localhost = QtWidgets.QPushButton("Servidor Local (localhost)")
        btn_localhost.setObjectName("presetButton")
        btn_localhost.clicked.connect(lambda: self.ip_input.setText("localhost"))
        
        presets_layout.addWidget(btn_rede_10)
        presets_layout.addWidget(btn_rede_192)
        presets_layout.addWidget(btn_localhost)
        
        main_layout.addWidget(presets_frame)

        # Espaço expansível
        main_layout.addStretch()

        # Botões OK/Cancelar
        buttons_frame = QtWidgets.QFrame()
        buttons_frame.setObjectName("buttonsFrame")
        buttons_layout = QtWidgets.QHBoxLayout(buttons_frame)
        buttons_layout.setContentsMargins(0, 15, 0, 0)
        
        cancel_button = QtWidgets.QPushButton("Cancelar")
        cancel_button.setObjectName("cancelButton")
        cancel_button.setMinimumHeight(40)
        cancel_button.clicked.connect(self.reject)
        
        ok_button = QtWidgets.QPushButton("Aplicar")
        ok_button.setObjectName("okButton")
        ok_button.setMinimumHeight(40)
        ok_button.setDefault(True)
        ok_button.clicked.connect(self.salvar_ip)
        
        buttons_layout.addStretch()
        buttons_layout.addWidget(cancel_button)
        buttons_layout.addWidget(ok_button)
        main_layout.addWidget(buttons_frame)

        # Layout principal do diálogo
        dialog_layout = QtWidgets.QVBoxLayout(self)
        dialog_layout.setContentsMargins(0, 0, 0, 0)
        dialog_layout.addWidget(scroll)

    def salvar_ip(self):
        novo_ip = self.ip_input.text().strip()
        if not novo_ip:
            QtWidgets.QMessageBox.warning(self, "Erro", "Por favor, digite um IP válido.")
            return
        
        # Verificar se o IP realmente mudou
        ip_atual = get_server_ip()
        if novo_ip == ip_atual:
            QtWidgets.QMessageBox.information(self, "Informação", "O IP já está configurado com este valor.")
            return
        
        # Testar conectividade antes de salvar
        if not self.testar_conectividade(novo_ip):
            msg = QtWidgets.QMessageBox(self)
            msg.setWindowTitle("Conexão Falhou")
            msg.setIcon(QtWidgets.QMessageBox.Warning)
            msg.setText(f"Não foi possível conectar ao servidor '{novo_ip}'.")
            msg.setInformativeText(
                "Possíveis causas:\n"
                "• Servidor PostgreSQL não está rodando\n"
                "• IP incorreto ou rede inacessível\n"
                "• Firewall bloqueando a conexão\n\n"
                "Deseja salvar mesmo assim?"
            )
            msg.setStandardButtons(QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
            msg.setDefaultButton(QtWidgets.QMessageBox.No)
            
            # Aplicar estilo adequado
            msg.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QMessageBox QLabel {
                    color: #2c3e50;
                    background-color: transparent;
                }
                QPushButton {
                    background-color: #3498db;
                    color: white;
                    border: none;
                    padding: 8px 20px;
                    border-radius: 4px;
                    min-width: 80px;
                }
                QPushButton:hover {
                    background-color: #2980b9;
                }
            """)
            
            if msg.exec_() == QtWidgets.QMessageBox.No:
                return
        
        try:
            atualizar_ip_servidor(novo_ip)
            QtWidgets.QMessageBox.information(
                self, 
                "Sucesso", 
                f"IP atualizado para: {novo_ip}\n\n"
                f"A tela de login será limpa para aplicar as alterações."
            )
            
            # Emitir sinal de que o IP mudou
            self.ip_changed.emit()
            self.accept()
            from database_config import reset_engine
            reset_engine()
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Erro", f"Erro ao salvar IP: {str(e)}")

    def testar_conectividade(self, ip):
        """Testa se consegue conectar no PostgreSQL do IP especificado"""
        try:
            # Se for localhost, usar o método do sistema
            if ip.lower() in ['localhost', '127.0.0.1']:
                try:
                    from sqlalchemy import text
                    with session_scope() as session:
                        session.execute(text("SELECT 1"))
                    return True
                except Exception as e:
                    logging.error(f"Erro ao conectar localhost: {e}")
                    return False
            
            # Para IPs remotos, fazer teste direto
            from sqlalchemy import create_engine, text
            import os
            from urllib.parse import quote_plus
            
            # Usar as mesmas credenciais do sistema
            usuario = os.getenv('DB_USER', '')
            senha = quote_plus(os.getenv('DB_PASSWORD', ''))
            nome_do_banco = os.getenv('DB_NAME', 'Materiais')
            
            # Criar URL de teste
            test_url = f'postgresql://{usuario}:{senha}@{ip}:5432/{nome_do_banco}'
            
            # Tentar conexão com timeout curto
            engine = create_engine(
                test_url,
                pool_timeout=3,
                connect_args={"connect_timeout": 3}
            )
            
            # Testar conexão
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            
            engine.dispose()
            return True
            
        except Exception as e:
            logging.error(f"Teste de conectividade falhou para {ip}: {e}")
            return False

    def apply_styles(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            
            QScrollArea {
                background-color: transparent;
                border: none;
            }
            
            #separator {
                background-color: #e0e0e0;
                max-height: 1px;
                margin: 10px 0;
            }
            
            #titleIcon {
                font-size: 28px;
                margin-right: 10px;
            }
            
            #dialogTitle {
                font-size: 20px;
                font-weight: 600;
                color: #2c3e50;
            }
            
            #currentCard {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                border-radius: 10px;
                padding: 5px;
            }
            
            #cardTitle {
                font-size: 12px;
                font-weight: 600;
                color: #000000;
                text-transform: uppercase;
                letter-spacing: 1px;
            }
            
            #currentIPValue {
                font-size: 18px;
                font-weight: bold;
                color: #000000;
                font-family: 'Consolas', 'Courier New', monospace;
            }
            
            #inputLabel {
                font-size: 14px;
                font-weight: 500;
                color: #34495e;
                margin-top: 10px;
            }
            
            #ipInput {
                padding: 12px 16px;
                border: 2px solid #ddd;
                border-radius: 8px;
                font-size: 15px;
                font-family: 'Consolas', 'Courier New', monospace;
                background: white;
                color: #2c3e50;
            }
            
            #ipInput:focus {
                border-color: #3498db;
                outline: none;
            }
            
            QGroupBox {
                font-size: 14px;
                font-weight: 600;
                color: #34495e;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin-top: 15px;
                padding-top: 15px;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 10px 0 10px;
                background-color: #f5f5f5;
            }
            
            #presetButton {
                background-color: white;
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: 500;
                color: #2c3e50;
                text-align: left;
                min-height: 45px;
            }
            
            #presetButton:hover {
                background-color: #3498db;
                border-color: #3498db;
                color: white;
            }
            
            #presetButton:pressed {
                background-color: #2980b9;
                border-color: #2980b9;
            }
            
            #buttonsFrame {
                border-top: 1px solid #e0e0e0;
                padding-top: 15px;
                background-color: transparent;
            }
            
            #okButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px 35px;
                font-size: 14px;
                font-weight: 600;
                min-width: 120px;
            }
            
            #okButton:hover {
                background-color: #229954;
            }
            
            #okButton:pressed {
                background-color: #1e8449;
            }
            
            #cancelButton {
                background-color: white;
                color: #7f8c8d;
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 12px 35px;
                font-size: 14px;
                font-weight: 500;
                min-width: 120px;
                margin-right: 10px;
            }
            
            #cancelButton:hover {
                background-color: #ecf0f1;
                border-color: #bdc3c7;
                color: #34495e;
            }
            
            #cancelButton:pressed {
                background-color: #d5dbdd;
            }
        """)