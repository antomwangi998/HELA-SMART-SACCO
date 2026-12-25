package com.helasacco.mobile.ui

import androidx.compose.animation.core.*
import androidx.compose.foundation.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.*
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.*

internal val Night = Color(0xFF05201C)
internal val Leaf = Color(0xFF7FE3BC)
internal val Gold = Color(0xFFF2CE82)
internal val Frost = Color.White.copy(alpha = .10f)
internal val Rim = Brush.linearGradient(listOf(Color.White.copy(.55f), Color.White.copy(.08f), Leaf.copy(.28f)))

/** Deep forest with soft light pools, so the translucent panels have something to show. */
@Composable
internal fun GlassBackground(content: @Composable BoxScope.() -> Unit) {
    Box(Modifier.fillMaxSize().background(Night)) {
        Canvas(Modifier.fillMaxSize()) {
            fun glow(color: Color, x: Float, y: Float, r: Float) {
                val c = Offset(size.width * x, size.height * y)
                drawCircle(Brush.radialGradient(listOf(color, Color.Transparent), c, size.width * r), size.width * r, c)
            }
            glow(Color(0xCC12876A), .95f, .08f, .85f)
            glow(Color(0x99207A8C), 0f, .45f, .75f)
            glow(Color(0x55C79A45), .9f, .72f, .6f)
            glow(Color(0x8816805A), .2f, 1f, .8f)
        }
        content()
    }
}

/** Sign-in button that folds into a ring with stacking coins while the request runs. */
@Composable
internal fun CoinButton(text: String, busy: Boolean, enabled: Boolean, onClick: () -> Unit) {
    BoxWithConstraints(Modifier.fillMaxWidth(), Alignment.Center) {
        val width by animateDpAsState(if (busy) 64.dp else maxWidth, spring(.75f, 300f), label = "morph")
        val shape = RoundedCornerShape(32.dp)
        Box(
            Modifier.width(width).height(64.dp).clip(shape)
                .background(if (busy) Brush.linearGradient(listOf(Frost, Frost)) else Brush.horizontalGradient(listOf(Leaf, Color(0xFFB9EFC9), Gold)), alpha = if (enabled || busy) 1f else .4f)
                .border(1.dp, Rim, shape)
                .clickable(enabled = enabled && !busy, role = Role.Button, onClick = onClick)
                .semantics { if (busy) contentDescription = "Signing in" },
            Alignment.Center,
        ) {
            if (busy) CoinStack() else Text(text, color = Night, style = MaterialTheme.typography.titleMedium, maxLines = 1)
        }
    }
}

@Composable
private fun CoinStack() {
    val loop = rememberInfiniteTransition(label = "coins")
    val t by loop.animateFloat(0f, 1f, infiniteRepeatable(tween(1500, easing = LinearEasing)), label = "t")
    Canvas(Modifier.size(64.dp)) {
        val inset = 4.dp.toPx()
        drawArc(
            Brush.sweepGradient(listOf(Leaf, Gold, Leaf)), t * 360f, 110f, false,
            Offset(inset, inset), Size(size.width - inset * 2, size.height - inset * 2),
            style = Stroke(3.dp.toPx(), cap = StrokeCap.Round),
        )
        val coin = Size(24.dp.toPx(), 8.dp.toPx())
        repeat(3) { i ->
            val p = ((t * 4f) - i).coerceIn(0f, 1f)
            val rest = 38.dp.toPx() - i * 7.dp.toPx()
            val y = rest - (1f - FastOutSlowInEasing.transform(p)) * 16.dp.toPx()
            val origin = Offset((size.width - coin.width) / 2, y)
            drawOval(Gold.copy(alpha = p), origin, coin)
            drawOval(Color(0xFF8A6420).copy(alpha = p), origin, coin, style = Stroke(1.dp.toPx()))
        }
    }
}

@Composable
internal fun GlassNavBar(items: List<Pair<String, ImageVector>>, selected: Int, onSelect: (Int) -> Unit) {
    val shape = RoundedCornerShape(28.dp)
    BoxWithConstraints(
        Modifier.navigationBarsPadding().padding(12.dp).fillMaxWidth().clip(shape)
            .background(Color(0xE60B332C)).border(1.dp, Rim, shape).padding(6.dp),
    ) {
        val slot = maxWidth / items.size
        val x by animateDpAsState(slot * selected, spring(.7f, 380f), label = "lens")
        Box(Modifier.offset(x = x).width(slot).height(56.dp).clip(RoundedCornerShape(22.dp)).background(Color.White.copy(.14f)))
        Row {
            items.forEachIndexed { i, (label, icon) ->
                val tint = if (i == selected) Leaf else Color.White.copy(.68f)
                Column(
                    Modifier.width(slot).height(56.dp).clip(RoundedCornerShape(22.dp))
                        .clickable(role = Role.Tab) { onSelect(i) }.semantics { this.selected = i == selected },
                    Arrangement.Center, Alignment.CenterHorizontally,
                ) {
                    Icon(icon, contentDescription = null, tint = tint, modifier = Modifier.size(22.dp))
                    Text(label, color = tint, fontSize = 10.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
        }
    }
}
