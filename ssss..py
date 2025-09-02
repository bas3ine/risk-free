//@version=1

// --- User Settings ---
var imbalance_ratio = 2.0
var min_volume = 100

// --- Main Logic ---
var i = 0
plots[2] array
// ให้แทนที่ "array_count(bar.clusters)" ด้วยฟังก์ชันที่ถูกต้อง
while (i < array_count(bar.clusters)) {
    var cluster = array.get(bar.clusters, i)
    
    var buy_vol = cluster.volume_ask
    var sell_vol = cluster.volume_bid
    
    if (buy_vol >= sell_vol * imbalance_ratio && buy_vol >= min_volume) {
        cluster.set_color("rgba(0, 255, 0, 0.5)")
    }
    
    else if (sell_vol >= buy_vol * imbalance_ratio && sell_vol >= min_volume) {
        cluster.set_color("rgba(255, 0, 0, 0.5)")
    }
    
    else {
        cluster.set_color(cluster.color)
    }
    
    i = i + 1
}


