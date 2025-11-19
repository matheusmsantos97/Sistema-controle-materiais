import configparser
import socket
import os

def get_local_ip():
    """Detecta o IP local da máquina"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except:
        return None

def detect_server_ip():
    """Detecta automaticamente qual servidor usar baseado na rede local"""
    local_ip = get_local_ip()
    
    if local_ip:
        print(f"IP local detectado: {local_ip}")
        
        if local_ip.startswith("10.1."):
            return "10.1.4.10"
        elif local_ip.startswith("192.168."):
            return "192.168.1.100"
        else:
            print("Rede não reconhecida, usando padrão.")
            return "10.1.4.10"
    else:
        print("Não foi possível detectar IP, usando padrão.")
        return "10.1.4.10"

def create_config_file():
    """Cria o arquivo config.ini com o IP correto"""
    server_ip = detect_server_ip()
    
    config = configparser.ConfigParser()
    config['DATABASE'] = {'server_ip': server_ip}
    
    with open('config.ini', 'w') as configfile:
        config.write(configfile)
    
    print(f"✅ Arquivo config.ini criado com server_ip = {server_ip}")
    return server_ip

def main():
    print("🔧 Configurando programa automaticamente...")
    print("-" * 50)
    
    # Verifica se já existe config.ini
    if os.path.exists('config.ini'):
        response = input("config.ini já existe. Sobrescrever? (s/n): ")
        if response.lower() != 's':
            print("Configuração cancelada.")
            return
    
    # Cria novo config.ini
    server_ip = create_config_file()
    
    print("-" * 50)
    print("✅ Configuração concluída!")
    print(f"📡 Servidor configurado: {server_ip}")
    print("🚀 Agora você pode executar o programa principal.")
    print("\nPressione ENTER para sair...")
    input()

if __name__ == "__main__":
    main()