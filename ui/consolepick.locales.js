'use strict';
// Astra XO by JazzBuzz (https://github.com/jazzbuzz/astraxo-gta6-save-editor) - Discord: https://discord.gg/vmpcVMerAN
// GPL-3.0 with the additional terms in NOTICE.md: whoever copies this keeps these two lines.
// 2.1.12 Choose your console (ui/consolepick.js): its words in the ten languages of ui/locales.js, added to window.UI_COPY,
// so the page reads them with t() and tv(). Short and plain: many users are no native speakers. {name}: PS5 or Xbox.
(() => {
  const LANGS = ['en', 'zh', 'zh-TW', 'ja', 'ko', 'es', 'pt-BR', 'de', 'fr', 'ru'];
  const ROWS = {
    cpTitle:['Choose your console', '选择你的主机', '選擇你的主機', 'ゲーム機を選んでください', '콘솔을 선택하세요', 'Elige tu consola', 'Escolha seu console', 'Wähle deine Konsole', 'Choisissez votre console', 'Выберите консоль'],
    cpSub:['You can switch any time in the left menu.', '随时可以在左侧菜单中切换。', '隨時可以在左側選單中切換。', '左のメニューでいつでも切り替えられます。', '왼쪽 메뉴에서 언제든지 바꿀 수 있어요.',
      'Puedes cambiarla cuando quieras en el menú de la izquierda.', 'Você pode trocar quando quiser no menu à esquerda.', 'Du kannst jederzeit im linken Menü wechseln.',
      'Vous pouvez changer à tout moment dans le menu de gauche.', 'Переключить можно в любой момент в меню слева.'],
    cpPs5Note:['Your PS5 on your home network', '通过家庭网络连接你的 PS5', '透過家用網路連線你的 PS5', '家のネットワークにある PS5', '집 네트워크에 있는 내 PS5', 'Tu PS5 en la red de tu casa',
      'Seu PS5 na rede da sua casa', 'Deine PS5 in deinem Heimnetz', 'Votre PS5 sur votre réseau domestique', 'Ваша PS5 в домашней сети'],
    cpXboxNote:['Cloud saves · Windows', '云存档 · Windows', '雲端存檔 · Windows', 'クラウドセーブ · Windows', '클라우드 세이브 · Windows', 'Partidas en la nube · Windows',
      'Saves na nuvem · Windows', 'Cloud-Spielstände · Windows', 'Sauvegardes cloud · Windows', 'Облачные сохранения · Windows'],
    cpLast:['Last used', '上次使用', '上次使用', '前回の選択', '마지막 선택', 'Última elegida', 'Último usado', 'Zuletzt benutzt', 'Dernier choix', 'Последний выбор'],
    cpRemember:['Remember my choice', '记住我的选择', '記住我的選擇', 'この選択を記憶する', '내 선택 기억하기', 'Recordar mi elección', 'Lembrar minha escolha', 'Meine Wahl merken', 'Retenir mon choix', 'Запомнить мой выбор'],
    cpRememberD:['Next time the editor starts right away with it.', '下次编辑器会直接用它打开。', '下次編輯器會直接用它開啟。', '次回はこのゲーム機ですぐに開きます。', '다음에는 이 콘솔로 바로 열려요.',
      'La próxima vez el editor abre directo con ella.', 'Na próxima vez o editor abre direto com ele.', 'Beim nächsten Mal startet der Editor gleich damit.',
      'La prochaine fois, l’éditeur s’ouvre directement avec elle.', 'В следующий раз редактор сразу откроется с ней.'],
    cpEnter:['Press Enter for {name}', '按 Enter 选择 {name}', '按 Enter 選擇 {name}', 'Enter で {name} を開始', 'Enter를 누르면 {name}', 'Pulsa Enter para {name}', 'Aperte Enter para {name}',
      'Enter drücken für {name}', 'Appuyez sur Entrée pour {name}', 'Нажмите Enter для {name}'],
    cpSkip:['Click or press a key to skip', '点击或按任意键跳过', '點擊或按任意鍵略過', 'クリックかキーでスキップ', '클릭하거나 아무 키나 눌러 건너뛰기', 'Haz clic o pulsa una tecla para saltar',
      'Clique ou aperte uma tecla para pular', 'Klicken oder eine Taste drücken zum Überspringen', 'Cliquez ou appuyez sur une touche pour passer', 'Нажмите мышью или любую клавишу, чтобы пропустить'],
    cpAgain:['Show the start screen', '显示开始画面', '顯示開始畫面', 'スタート画面を表示', '시작 화면 보기', 'Mostrar la pantalla de inicio', 'Mostrar a tela inicial', 'Startbildschirm zeigen',
      'Afficher l’écran de démarrage', 'Показать стартовый экран']
  };
  LANGS.forEach((lang, i)=>{
    const to = window.UI_COPY?.[lang];
    if (!to) return;
    for (const [key, row] of Object.entries(ROWS)) to[key] = row[i];
  });
})();
