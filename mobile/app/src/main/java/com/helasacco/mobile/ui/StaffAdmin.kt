package com.helasacco.mobile.ui

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.helasacco.mobile.data.*

private val staffRoleChoices = listOf(
    "teller", "senior_teller", "loans_officer", "senior_loans_officer", "credit_analyst",
    "field_officer", "accountant", "branch_manager", "manager", "auditor", "admin",
)

@Composable
private fun Chips(options: List<Pair<String, String>>, chosen: String, onPick: (String) -> Unit) {
    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        options.forEach { (id, label) -> FilterChip(selected = id == chosen, onClick = { onPick(id) }, label = { Text(label) }) }
    }
}

/** Staff accounts list for administrators, shown inside the Control tab. */
@Composable
internal fun StaffAdminSection(viewModel: AppViewModel, me: User) {
    var staff by remember { mutableStateOf<List<User>>(emptyList()) }
    var adding by remember { mutableStateOf(false) }
    var toggling by remember { mutableStateOf<User?>(null) }
    val branches by viewModel.branches.collectAsStateWithLifecycle()
    suspend fun reload() { staff = viewModel.api.staff().filter { it.role != "member" } }
    LaunchedEffect(Unit) { viewModel.call { reload() } }

    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.weight(1f)) { SectionTitle("Staff accounts", "${staff.size} users") }
            HelaActionButton(onClick = { adding = true }) { Text("Add staff") }
        }
        staff.forEach { person ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(person.fullName, fontWeight = FontWeight.Bold)
                        Text(person.role.replace('_', ' '), style = MaterialTheme.typography.bodySmall)
                    }
                    if (person.id != me.id) HelaTextAction(onClick = { toggling = person }) { Text(if (person.isActive) "Deactivate" else "Reactivate") }
                }
            }
        }
    }

    toggling?.let { person ->
        val verb = if (person.isActive) "Deactivate" else "Reactivate"
        AlertDialog(
            onDismissRequest = { toggling = null },
            title = { Text("$verb ${person.fullName}?") },
            confirmButton = {
                TextButton(onClick = {
                    toggling = null
                    viewModel.call("Staff account updated") {
                        viewModel.api.staffStatus(person.id, verb.lowercase())
                        reload()
                    }
                }) { Text(verb) }
            },
            dismissButton = { TextButton(onClick = { toggling = null }) { Text("Cancel") } },
        )
    }

    if (adding) {
        var name by remember { mutableStateOf("") }
        var username by remember { mutableStateOf("") }
        var password by remember { mutableStateOf("") }
        var role by remember { mutableStateOf("teller") }
        var branch by remember { mutableStateOf("") }
        val needsBranch = role !in setOf("admin", "manager", "auditor")
        val valid = name.trim().length >= 2 && username.trim().matches(Regex("[A-Za-z0-9_.-]{3,80}")) &&
            password.length >= 12 && (!needsBranch || branch.isNotEmpty())
        AlertDialog(
            onDismissRequest = { adding = false },
            title = { Text("Add staff") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    HelaField(name, { name = it }, "Full name")
                    HelaField(username, { username = it }, "Username")
                    HelaField(password, { password = it }, "Password (12+ characters)", password = true)
                    Text("Role")
                    Chips(staffRoleChoices.map { it to it.replace('_', ' ') }, role) { role = it }
                    Text(if (needsBranch) "Branch (required)" else "Branch (optional)")
                    Chips(branches.map { it.id to it.name }, branch) { branch = it }
                }
            },
            confirmButton = {
                TextButton(enabled = valid, onClick = {
                    val body = mutableMapOf("full_name" to name.trim(), "username" to username.trim(), "password" to password, "role" to role)
                    if (branch.isNotEmpty()) body["branch_id"] = branch
                    adding = false
                    viewModel.call("Staff account created") {
                        viewModel.api.createStaff(body)
                        reload()
                    }
                }) { Text("Create") }
            },
            dismissButton = { TextButton(onClick = { adding = false }) { Text("Cancel") } },
        )
    }
}

/** Gives a member their own login with a temporary password. */
@Composable
internal fun PortalAccessButton(viewModel: AppViewModel, member: Member) {
    var open by remember { mutableStateOf(false) }
    HelaTextAction(onClick = { open = true }) { Text("Portal access") }
    if (!open) return
    var password by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = { open = false },
        title = { Text("Portal access for ${member.firstName}") },
        text = { HelaField(password, { password = it }, "Temporary password (12+)", password = true) },
        confirmButton = {
            TextButton(enabled = password.length in 12..128, onClick = {
                open = false
                viewModel.call("Portal access created") { viewModel.api.portalAccess(member.id, mapOf("temporary_password" to password)) }
            }) { Text("Create") }
        },
        dismissButton = { TextButton(onClick = { open = false }) { Text("Cancel") } },
    )
}

/** Recent transactions on an account, with reversal for supervisors. */
@Composable
internal fun HistoryButton(viewModel: AppViewModel, account: Account, role: String?) {
    var open by remember { mutableStateOf(false) }
    HelaTextAction(onClick = { open = true }) { Text("History") }
    if (!open) return
    var rows by remember { mutableStateOf<List<PostedTransaction>?>(null) }
    var target by remember { mutableStateOf<PostedTransaction?>(null) }
    var reason by remember { mutableStateOf("") }
    val canReverse = role in setOf("super_admin", "admin", "manager", "branch_manager")
    LaunchedEffect(account.id) { viewModel.call { rows = viewModel.api.accountHistory(account.id) } }
    val chosen = target
    AlertDialog(
        onDismissRequest = { open = false },
        title = { Text(if (chosen == null) account.accountNo else "Reverse ${chosen.transactionRef}?") },
        text = {
            if (chosen != null) HelaField(reason, { reason = it.take(240) }, "Reason (8+ characters)")
            else Column(Modifier.heightIn(max = 360.dp).verticalScroll(rememberScrollState())) {
                val list = rows
                if (list == null) Text("Loading…") else if (list.isEmpty()) Text("No transactions yet")
                list?.forEach { tx ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("${tx.transactionType.replace('_', ' ')}  ${formatMoney(tx.amountMinor / 100.0)}")
                            Text(tx.transactionRef, style = MaterialTheme.typography.labelSmall)
                        }
                        if (canReverse && "revers" !in tx.transactionType) TextButton(onClick = { target = tx; reason = "" }) { Text("Reverse") }
                    }
                }
            }
        },
        confirmButton = {
            if (chosen != null) TextButton(enabled = reason.trim().length >= 8, onClick = {
                open = false
                target = null
                viewModel.call("Transaction reversed") {
                    viewModel.api.reverse(chosen.id, mapOf("reason" to reason.trim()))
                    viewModel.reloadAccounts(account.memberId)
                }
            }) { Text("Reverse") }
        },
        dismissButton = { TextButton(onClick = { if (chosen != null) target = null else open = false }) { Text(if (chosen != null) "Back" else "Close") } },
    )
}
