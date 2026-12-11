# Solución de problemas

## El borde del diseño sale cortado

Tu impresora no llega hasta el borde del papel. Elígela en **Editar → Configuración… → Impresión → Impresora**: la vista previa raya el borde al que no llega, e **Imprimir → Papel** dice qué **Margen** basta. Elige ese margen.

## La página sale demasiado pequeña o grande

Imprime **Ver → Página de prueba de la impresora** al 100 % y mide sus cuadrados con una regla. Si no miden lo que deben, elige «Tamaño real» o 100 % en el cuadro de impresión, y desactiva «Ajustar a la página» o «Escalar para ajustar». Comprueba que **Imprimir → Papel → Tamaño** coincide con el papel de la impresora: Carta o A4.

## Un libro para doblar y grapar sale desordenado

Imprime a doble cara, girando por el borde corto, y deja las hojas en el orden en que salen. Los reversos de las cartas de memoria se giran por el lado largo.

## Las letras se ven distintas en otro ordenador

Los laberintos de palabras y las páginas de nombre usan las fuentes instaladas en tu ordenador, así que sus letras pueden verse algo distintas de un ordenador a otro. Las fuentes de caligrafía y de Más fácil de leer vienen con Inkline, y los PDF llevan las fuentes que usan, así que un PDF se ve igual en todas partes.

Si el texto japonés sale como cuadros vacíos (□), no se ha encontrado ninguna fuente japonesa. Inkline trae Noto Sans JP, pero algunos paquetes la quitan: instala una fuente japonesa como Noto Sans CJK JP (en Linux, el paquete fonts-noto-cjk) y reinicia Inkline.

## Actualizaciones

La primera vez que se abre, Inkline pregunta si debe buscar actualizaciones. **Ayuda → Buscar actualizaciones…** busca ahora, y **Ayuda → Buscar actualizaciones automáticamente** elige cuándo: **Nunca**, **Al abrir Inkline**, o también con Inkline cerrado. Cuando hay una versión nueva, elige **Actualizar ahora**, **Novedades**, **Más tarde** u **Omitir esta versión**.

- «No se pudo buscar actualizaciones»: comprueba la conexión a internet y vuelve a intentarlo.
- Un Flatpak, un Snap o una copia ejecutada desde el código fuente se actualiza por esa vía, no desde Inkline: en su lugar se abre la página de la versión.
- **Ayuda → Novedades** muestra qué ha cambiado en esta versión.

## Inkline va lento

Los cuadernillos, pósteres y juegos para la clase grandes tardan en dibujarse: un mensaje muestra el progreso, y **Cancelar** (o Esc) lo detiene. **150 ppp** en **Imprimir → Papel → Resolución** dibuja más rápido.

## Los ajustes parecen raros

**Ajustes guardados → Empezar de cero (valores iniciales)** devuelve todas las opciones. **Editar → Configuración…** muestra con qué empiezan los proyectos nuevos.

## Pasatiempos de proyectos antiguos

Los proyectos, plantillas y ajustes guardados con Inkline 6.6 o anterior muestran exactamente los mismos pasatiempos de siempre. Inkline 7.0 crea los kakuros de una forma algo distinta: después de **Nuevo diseño**, los kakuros de un proyecto antiguo se crean de la nueva forma, con otros números iniciales. Todos los demás pasatiempos se crean como antes.

## ¿Sigues atascado?

**Ayuda → Acerca de Inkline** muestra tu versión. **Ayuda → Informar de un problema…** abre un informe de error en la página de Inkline en GitHub con tu versión y tu sistema ya rellenados, y **Ayuda → Sugerir una función…** abre uno para una idea. Necesitas una cuenta de GitHub; **Copiar los datos** te da el texto para enviarlo de otra forma.

## Desinstalar Inkline

Si Inkline busca actualizaciones con Inkline cerrado, desactívalo primero: **Ayuda → Buscar actualizaciones automáticamente → Nunca**. Luego quita Inkline según cómo lo instalaste:

- Windows: Configuración → Aplicaciones → Inkline → Desinstalar, o `winget uninstall Gshoe2006.Inkline`. Una copia portátil: borra su carpeta.
- Mac: arrastra Inkline de Aplicaciones a la Papelera, o `brew uninstall --cask inkline`.
- Linux: `sudo apt remove inkline`, `sudo dnf remove inkline` o `sudo pacman -R inkline`; `flatpak uninstall io.github.gshoe2006.Inkline`; `sudo snap remove inkline`; para el `.run`, `sh ~/.local/share/inkline/uninstall.sh`. Una AppImage: borra el archivo.
- Android: mantén pulsado el icono de Inkline y elige Desinstalar.

Tus proyectos y páginas guardadas siguen donde los guardaste. La configuración de Inkline, los ajustes guardados y las listas de clase también se quedan, así que una instalación nueva empieza donde lo dejaste: para quitarlos, borra la carpeta `%APPDATA%\Inkline` en Windows, o `~/.config/inkline` en Mac o Linux (Flatpak: `~/.var/app/io.github.gshoe2006.Inkline`). Snap y Android los quitan con la aplicación.

Ver también: [Imprimir](printing.md), [Proyectos y ajustes guardados](projects-and-presets.md).
