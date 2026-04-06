const canvas = document.getElementById('tetris-canvas');
const context = canvas.getContext('2d');
const scoreElement = document.getElementById('score');
const levelElement = document.getElementById('level'); // ← level表示用要素を取得
const messageOverlay = document.getElementById('message-overlay');
const restartButton = document.getElementById('restart-button'); // ← リスタートボタン
const highScoreElement = document.getElementById('high-score'); // ← ハイスコアをゲット

const COLS = 10;
const ROWS = 20;
const BLOCK_SIZE = 30;

const COLORS = [
    null, 'cyan', 'blue', 'orange', 'yellow', 'green', 'purple', 'red'
];

const SHAPES = [
    [], // 0番目は空
    [[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]], // I
    [[2, 0, 0], [2, 2, 2], [0, 0, 0]], // J
    [[0, 0, 3], [3, 3, 3], [0, 0, 0]], // L
    [[4, 4], [4, 4]], // O
    [[0, 5, 5], [5, 5, 0], [0, 0, 0]], // S
    [[0, 6, 0], [6, 6, 6], [0, 0, 0]], // T
    [[7, 7, 0], [0, 7, 7], [0, 0, 0]]  // Z
];

let board = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
let piece;
let score = 0;
let level = 1;                 // ← level変数を追加
let dropInterval = 1000;       // ← 落下間隔を変数にする (初期値: 1000ms)
let isPaused = false;
let gameOver = false;

class Piece {
    constructor(shape) {
        this.shape = shape;
        this.color = COLORS[shape.flat().find(v => v > 0)];
        this.x = 3;
        this.y = 0;
    }
}

function newPiece() {
    const rand = Math.floor(Math.random() * (SHAPES.length - 1)) + 1;
    piece = new Piece(SHAPES[rand]);
    if (!isValidMove(piece.shape, piece.x, piece.y)) {
        gameOver = true;
        showMessage("GAME OVER");
        restartButton.style.display = 'inline-block'; // ← リスタートボタンを表示する
        submitScore(score).then(() => {
            // 送信が終わったら、最新の最高点を再読み込み
            loadHighScore();
        });
    }
}

function draw() {
    // ボード（固定されたブロック）を描画
    context.clearRect(0, 0, canvas.width, canvas.height);
    board.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value > 0) {
                context.fillStyle = COLORS[value];
                context.fillRect(x * BLOCK_SIZE, y * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE);
            }
        });
    });

    // 動いているピースを描画
    if (piece) {
        context.fillStyle = piece.color;
        piece.shape.forEach((row, y) => {
            row.forEach((value, x) => {
                if (value > 0) {
                    context.fillRect((piece.x + x) * BLOCK_SIZE, (piece.y + y) * BLOCK_SIZE, BLOCK_SIZE, BLOCK_SIZE);
                }
            });
        });
    }
}

function moveDown() {
    if (gameOver || isPaused) return;

    if (isValidMove(piece.shape, piece.x, piece.y + 1)) {
        piece.y++;
    } else {
        lockPiece();
        clearLines();
        newPiece();
    }
}

function isValidMove(shape, gridX, gridY) {
    for (let y = 0; y < shape.length; y++) {
        for (let x = 0; x < shape[y].length; x++) {
            if (shape[y][x] > 0) {
                let pX = gridX + x;
                let pY = gridY + y;
                if (pX < 0 || pX >= COLS || pY >= ROWS || (pY >= 0 && board[pY][pX] > 0)) {
                    return false;
                }
            }
        }
    }
    return true;
}

function lockPiece() {
    piece.shape.forEach((row, y) => {
        row.forEach((value, x) => {
            if (value > 0) {
                board[piece.y + y][piece.x + x] = value;
            }
        });
    });
}

function rotate() {
    const shape = piece.shape;
    const N = shape.length;
    let newShape = shape.map((_, i) => shape.map(col => col[i])).reverse();
    if (isValidMove(newShape, piece.x, piece.y)) {
        piece.shape = newShape;
    }
}

function clearLines() {
    let linesCleared = 0;
    for (let y = ROWS - 1; y >= 0; y--) {
        if (board[y].every(value => value > 0)) {
            linesCleared++;
            board.splice(y, 1);
            board.unshift(Array(COLS).fill(0));
            y++; // spliceで配列がずれたので、同じ行を再チェック
        }
    }
    if (linesCleared > 0) {
        score += linesCleared * 100 *level; // レベルに応じてスコアボーナス
        scoreElement.innerText = score;
	updateLevel(); // レベルアップ判定関数を呼び出す
    }
}

// レベルアップ判定を行う
function updateLevel() {
    const newLevel = Math.floor(score / 500) + 1; // 500点ごとにレベルアップ
    if (newLevel > level) {
        level = newLevel;
        levelElement.innerText = level;
        // レベルが上がるごとに落下間隔を短くする (速くする)
        // Math.maxで最低速度を保証 (速くなりすぎないように)
        dropInterval = Math.max(1000 - (level - 1) * 75, 200); 
        console.log(`Level UP! New Interval: ${dropInterval}ms`);
    }
}

function togglePause() {
    if (gameOver) return;
    isPaused = !isPaused;
    if (isPaused) {
        showMessage("PAUSED");
    } else {
        hideMessage();
        gameLoop();
    }
}

function showMessage(text) {
    messageOverlay.textContent = text;
    messageOverlay.style.display = 'block';
}

function hideMessage() {
    messageOverlay.style.display = 'none';
}

document.addEventListener('keydown', event => {
    // ゲームで使うキーのリスト
    const gameKeys = ['ArrowLeft', 'ArrowRight', 'ArrowDown', 'ArrowUp', 'Space'];

    // 押されたキーがゲームで使うキーではない場合、何もしない
    if (!gameKeys.includes(event.code)) {
        return;
    }

    // ★★★★★ この一行が重要 ★★★★★
    // ブラウザのデフォルト動作（スクロールなど）をキャンセル
    event.preventDefault();

    if (gameOver) return;

    if (event.code === 'Space') {
        togglePause();
        return; // ポーズ中は他のキーを無効にする
    }
    
    if (isPaused) return;

    if (event.code === 'ArrowLeft' && isValidMove(piece.shape, piece.x - 1, piece.y)) {
        piece.x--;
    } else if (event.code === 'ArrowRight' && isValidMove(piece.shape, piece.x + 1, piece.y)) {
        piece.x++;
    } else if (event.code === 'ArrowDown') {
        moveDown();
    } else if (event.code === 'ArrowUp') {
        rotate();
    }
    draw();
});

let lastTime = 0;
function gameLoop(time = 0) {
    if (isPaused || gameOver) return;

    const deltaTime = time - lastTime;
    if (deltaTime > dropInterval) { // 1秒ごとにブロックが落ちる
        moveDown();
        lastTime = time;
    }
    draw();
    requestAnimationFrame(gameLoop);
}

// ゲーム開始
newPiece();
gameLoop();
loadHighScore();



// リスタートボタンがクリックされたときの処理
restartButton.addEventListener('click', () => {
    // 1. ゲームの状態をすべて初期値に戻す
    board = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
    score = 0;
    level = 1;
    dropInterval = 1000;
    gameOver = false;

    // 2. 表示を更新する
    scoreElement.innerText = score;
    levelElement.innerText = level;
    hideMessage(); // "GAME OVER"メッセージを消す
    restartButton.style.display = 'none'; // リスタートボタンを再び隠す

    // 3. 新しいゲームを開始する
    newPiece();
    gameLoop();
});


// サーバーから最高点を読み込んで表示する関数
async function loadHighScore() {
    try {
        const response = await fetch('/api/score'); // GETリクエスト
        const data = await response.json();
        highScoreElement.innerText = data.highscore;
    } catch (error) {
        console.error('Failed to load high score:', error);
        highScoreElement.innerText = 'N/A';
    }
}

// サーバーに今回のスコアを送信する関数
async function submitScore(finalScore) {
    try {
        await fetch('/api/score', {
            method: 'POST', // POSTリクエスト
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ score: finalScore }), // スコアをJSON形式で送信
        });
    } catch (error) {
        console.error('Failed to submit score:', error);
    }
}