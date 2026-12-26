# Solução de problemas

## A borda do desenho sai cortada

A sua impressora não alcança a borda do papel. Escolha a impressora em **Editar → Configurações… → Impressão → Impressora**: a prévia hachura a borda que ela não alcança, e **Imprimir → Papel** diz qual **Margem** basta. Escolha essa margem.

## A página sai pequena ou grande demais

Imprima **Exibir → Página de teste da impressora** a 100% e meça os quadrados com uma régua. Se o tamanho estiver errado, escolha "Tamanho real" ou 100% na janela de impressão, e desligue "Ajustar à página" ou "Ajustar ao tamanho". Confira se **Imprimir → Papel → Tamanho** é igual ao papel da impressora: Carta ou A4.

## Um livreto para dobrar e grampear sai fora de ordem

Imprima em frente e verso, virando pela borda curta, e mantenha as folhas na ordem em que saem. Os versos das cartas de memória viram pela borda longa.

## As letras ficam diferentes em outro computador

Labirintos de palavras e páginas de nome usam as fontes instaladas no seu computador, então as letras podem ficar um pouco diferentes de um computador para outro. As fontes de caligrafia e de Mais fácil de ler vêm com o Inkline, e os PDFs levam as fontes que usam, então um PDF fica igual em qualquer lugar.

Textos em japonês, chinês ou coreano aparecem como quadrados vazios (□) quando nenhuma fonte para eles é encontrada. O Inkline vem com a Noto Sans JP, SC e KR, mas alguns pacotes as deixam de fora: instale a Noto Sans CJK (no Linux, o pacote fonts-noto-cjk) e reinicie o Inkline.

## Atualizações

Na primeira abertura, o Inkline pergunta se deve procurar atualizações. **Ajuda → Procurar atualizações…** procura agora, e **Ajuda → Procurar atualizações automaticamente** escolhe quando: **Nunca**, **Ao abrir o Inkline**, ou também com o Inkline fechado. Quando há uma versão nova, escolha **Atualizar agora**, **Novidades**, **Mais tarde** ou **Ignorar esta versão**.

- "Não foi possível procurar atualizações": verifique a conexão com a internet e tente de novo.
- Um Flatpak, um Snap ou uma cópia executada a partir do código-fonte é atualizado por eles, não pelo Inkline: ele abre a página da versão.
- **Ajuda → Novidades** mostra o que mudou nesta versão.

## O Inkline está lento

Livretos, pôsteres e conjuntos para a turma grandes demoram para ser desenhados: uma mensagem mostra o andamento, e **Cancelar** (ou Esc) interrompe. **150 dpi** em **Imprimir → Papel → Resolução** desenha mais rápido.

## As configurações parecem estranhas

**Predefinições → Começar do zero (padrão)** volta todas as opções. **Editar → Configurações…** mostra com o que os projetos novos começam.

## Passatempos de projetos antigos

Projetos, moldes e configurações salvos no Inkline 6.6 ou anterior mostram exatamente os mesmos passatempos de sempre. O Inkline 7.0 cria os kakuros de um jeito um pouco diferente: depois de **Novo desenho**, os kakuros de um projeto antigo são criados do novo jeito, com outros números iniciais. Todos os outros passatempos são criados como antes.

## Ainda com problemas?

**Ajuda → Sobre o Inkline** mostra a sua versão. **Ajuda → Relatar um problema…** abre um relatório de erro na página do Inkline no GitHub com a sua versão e o seu sistema já preenchidos, e **Ajuda → Sugerir um recurso…** abre um para uma ideia. É preciso uma conta no GitHub; **Copiar os detalhes** dá o texto para enviar de outra forma.

## Desinstalar o Inkline

Se o Inkline procura atualizações com o Inkline fechado, desative isso primeiro: **Ajuda → Procurar atualizações automaticamente → Nunca**. Depois remova o Inkline do jeito que você o instalou:

- Windows: Configurações → Aplicativos → Inkline → Desinstalar, ou `winget uninstall Gshoe2006.Inkline`. Uma cópia portátil: apague a pasta dela.
- Mac: arraste o Inkline de Aplicativos para o Lixo, ou `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` ou `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; para o `.run`, `sh ~/.local/share/inkline/uninstall.sh`. Uma AppImage: apague o arquivo.
- Android: toque e segure o ícone do Inkline e escolha Desinstalar.

Seus projetos e páginas salvas continuam onde você os salvou. As configurações, predefinições e listas de turma do Inkline também ficam, então uma instalação nova começa de onde você parou: para removê-las, apague a pasta `%APPDATA%\Inkline` no Windows, ou `~/.config/inkline` no Mac ou no Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). O Snap e o Android as removem junto com o app.

Veja também: [Impressão](printing.md), [Projetos e predefinições](projects-and-presets.md).
