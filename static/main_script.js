// 'color-button'というIDを持つボタン要素を取得
const changeColorBtn = document.getElementById('color-button');

// ボタンがクリックされたときに実行する関数を登録
changeColorBtn.addEventListener('click', () => {
    // ランダムな色を生成する関数を呼び出す
    const randomColor = getRandomColor();
    // ページの背景色をそのランダムな色に変更する
    document.body.style.backgroundColor = randomColor;
});

// ランダムな16進数のカラーコードを生成する関数
function getRandomColor() {
    const letters = '0123456789ABCDEF';
    let color = '#';
    for (let i = 0; i < 6; i++) {
        color += letters[Math.floor(Math.random() * 16)];
    }
    return color;
}
