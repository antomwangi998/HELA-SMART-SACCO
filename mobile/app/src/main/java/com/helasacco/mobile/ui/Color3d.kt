package com.helasacco.mobile.ui

import androidx.compose.foundation.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.*
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp

internal val Coral = listOf(Color(0xFFFF9A76), Color(0xFFE0475B))
internal val Sky = listOf(Color(0xFF6FD6FF), Color(0xFF2A6FDB))
internal val Sun = listOf(Color(0xFFFFE27A), Color(0xFFE8920C))
internal val Grape = listOf(Color(0xFFD59BFF), Color(0xFF7A3FD1))
internal val Lime = listOf(Color(0xFF9CF0B4), Color(0xFF0E9F6E))

/** Raised, glossy icon tile. */
@Composable
internal fun GlossIcon(icon: ImageVector, colors: List<Color>, size: Int = 52) {
    val shape = RoundedCornerShape((size * .32f).dp)
    Box(
        Modifier.size(size.dp).shadow(8.dp, shape, spotColor = colors.last()).clip(shape)
            .background(Brush.linearGradient(colors))
            .background(Brush.verticalGradient(0f to Color.White.copy(.45f), .5f to Color.Transparent))
            .border(1.dp, Color.White.copy(.4f), shape),
        Alignment.Center,
    ) { Icon(icon, contentDescription = null, tint = Color.White, modifier = Modifier.size((size * .52f).dp)) }
}

@Composable
internal fun QuickAction(label: String, icon: ImageVector, colors: List<Color>, modifier: Modifier, onClick: () -> Unit) {
    Column(
        modifier.clip(RoundedCornerShape(18.dp)).clickable(onClick = onClick).padding(vertical = 8.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        GlossIcon(icon, colors)
        Text(label, style = MaterialTheme.typography.labelMedium, maxLines = 1)
    }
}

/** Three stacks of gold coins, growing left to right. */
@Composable
internal fun CoinArt(modifier: Modifier) {
    Canvas(modifier) {
        val w = size.width / 3.4f
        val h = size.height / 9f
        repeat(3) { stack ->
            repeat(2 + stack * 2) { n ->
                val at = Offset(stack * w * 1.2f, size.height - h * 2 - n * h)
                drawOval(Color(0xFF9A6512), at.copy(y = at.y + h * .35f), Size(w, h * 1.6f))
                drawOval(Brush.horizontalGradient(Sun, at.x, at.x + w), at, Size(w, h * 1.6f))
            }
        }
    }
}
