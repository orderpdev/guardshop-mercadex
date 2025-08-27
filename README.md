# GuardShop - Sistema de Monitoramento de Segurança

GuardShop é um sistema de vigilância inteligente que usa OpenCV para detectar movimento, gravar visitas de clientes automaticamente e fornecer um dashboard web para monitoramento de atividades da loja.

## Características

- **Detecção de Movimento**: Usa OpenCV para detectar quando pessoas entram e saem da loja
- **Gravação Automática**: Cria clipes individuais para cada visita
- **Organização Automática**: Organiza vídeos por data em pastas estruturadas
- **Dashboard Web**: Interface web intuitiva para visualizar visitas e status das câmeras
- **Múltiplas Câmeras**: Suporte para câmeras USB e IP/RTSP
- **Base de Dados**: Registra informações de visitas em SQLite
- **Configuração Flexível**: Sistema de configuração baseado em JSON

## Requisitos do Sistema

### Software
- Python 3.7+
- OpenCV 4.0+
- Flask
- SQLite

### Hardware
- Câmeras USB ou IP com suporte RTSP
- Processador com capacidade para processamento de vídeo em tempo real
- Espaço em disco suficiente para armazenar gravações

## Instalação

1. **Clone ou baixe o projeto**
   ```bash
   git clone <repository-url>
   cd guardshop
   ```

2. **Instale as dependências**
   ```bash
   pip install flask opencv-python sqlite3
   ```

3. **Execute o sistema**
   ```bash
   python app.py
   ```

4. **Acesse o dashboard**
   Abra seu navegador e vá para: `http://localhost:5000`

## Configuração de Câmeras

### Câmeras USB
- Para a primeira câmera USB conectada: `0`
- Para a segunda câmera USB: `1`
- Para a terceira câmera USB: `2`

### Câmeras IP/RTSP
Formato geral: `rtsp://usuario:senha@ip:porta/stream`

Exemplos:
- Com autenticação: `rtsp://admin:123456@192.168.1.100:554/stream1`
- Sem autenticação: `rtsp://192.168.1.100:554/stream1`

### Como Configurar

1. Acesse o dashboard em `http://localhost:5000`
2. Clique em "Configurar Câmeras"
3. Adicione suas câmeras com os parâmetros corretos
4. Teste as conexões
5. Salve a configuração
6. Retorne ao dashboard e inicie o monitoramento

## Estrutura do Projeto

