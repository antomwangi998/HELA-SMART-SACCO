package com.helasacco.mobile.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.helasacco.mobile.data.Dashboard
import com.helasacco.mobile.data.LoanSummary
import java.util.Locale

private val Green = Color(0xFF006C4C)
private val GreenDark = Color(0xFF004D36)
private val Surface = Color(0xFFF5F8F6)

@Composable
fun HelaApp(viewModel: AppViewModel) {
    val loggedIn by viewModel.isLoggedIn.collectAsStateWithLifecycle()
    MaterialTheme(colorScheme = lightColorScheme(primary = Green, secondary = GreenDark, surface = Surface)) {
        if (loggedIn) {
            val dashboard by viewModel.dashboard.collectAsStateWithLifecycle()
            val statement by viewModel.statement.collectAsStateWithLifecycle()
            val loans by viewModel.loans.collectAsStateWithLifecycle()
            val busy by viewModel.busy.collectAsStateWithLifecycle()
            val error by viewModel.error.collectAsStateWithLifecycle()
            var tab by remember { mutableIntStateOf(0) }
            Scaffold(
                containerColor = Surface,
                bottomBar = {
                    NavigationBar(containerColor = Color.White) {
                        listOf("Home", "Statement", "Loans", "Profile").forEachIndexed { index, label ->
                            NavigationBarItem(selected = tab == index, onClick = { tab = index }, label = { Text(label) })
                        }
                    }
                },
            ) { padding ->
                Box(Modifier.padding(padding).fillMaxSize()) {
                    if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
                    when (tab) {
                        0 -> dashboard?.let { HomeScreen(it, { tab = 1 }, { tab = 2 }, viewModel) } ?: LoadingScreen()
                        1 -> statement?.let { StatementScreen(it.transactions) } ?: LoadingScreen()
                        2 -> loans?.let { LoansScreen(it.loans, viewModel) } ?: LoadingScreen()
                        3 -> ProfileScreen(dashboard, viewModel)
                    }
                    error?.let { message ->
                        Snackbar(modifier = Modifier.align(Alignment.BottomCenter).padding(16), action = {
                            TextButton(onClick = { viewModel.clearError() }) { Text("Close") }
                        }) { Text(message) }
                    }
                }
            }
        } else {
            AuthScreen(viewModel)
        }
    }
}

@Composable
private fun AuthScreen(viewModel: AppViewModel) {
    var register by remember { mutableStateOf(false) }
    val busy by viewModel.busy.collectAsStateWithLifecycle()
    val error by viewModel.error.collectAsStateWithLifecycle()
    Column(Modifier.fillMaxSize().background(Green).verticalScroll(rememberScrollState())) {
        Spacer(Modifier.height(56.dp))
        Text("HELA", color = Color.White, modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Center, fontSize = 34.sp, fontWeight = FontWeight.Bold)
        Text("SMART SACCO", color = Color.White.copy(alpha = .85f), modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Center, letterSpacing = 2.sp)
        Spacer(Modifier.height(32.dp))
        Card(Modifier.fillMaxWidth().fillMaxHeight().padding(horizontal = 16.dp).defaultMinSize(minHeight = 600.dp), shape = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp), colors = CardDefaults.cardColors(containerColor = Color.White)) {
            Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(if (register) "Create account" else "Member login", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
                if (register) {
                    var first by remember { mutableStateOf("") }; var last by remember { mutableStateOf("") }
                    var phone by remember { mutableStateOf("") }; var id by remember { mutableStateOf("") }
                    var email by remember { mutableStateOf("") }; var password by remember { mutableStateOf("") }
                    OutlinedTextField(first, { first = it }, label = { Text("First name") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(last, { last = it }, label = { Text("Last name") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(phone, { phone = it }, label = { Text("Phone") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(id, { id = it }, label = { Text("National ID") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(email, { email = it }, label = { Text("Email (optional)") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(password, { password = it }, label = { Text("Password") }, visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
                    Button(onClick = { viewModel.register(first, last, phone, id, email, password) }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("Register") }
                } else {
                    var phone by remember { mutableStateOf("") }; var password by remember { mutableStateOf("") }
                    OutlinedTextField(phone, { phone = it }, label = { Text("Phone or username") }, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(password, { password = it }, label = { Text("Password") }, visualTransformation = PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
                    Button(onClick = { viewModel.login(phone, password) }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text(if (busy) "Signing in..." else "Sign in") }
                }
                TextButton(onClick = { viewModel.clearError(); register = !register }, modifier = Modifier.align(Alignment.CenterHorizontally)) {
                    Text(if (register) "Already a member? Sign in" else "New member? Register")
                }
                error?.let { Text(it, color = MaterialTheme.colorScheme.error, modifier = Modifier.fillMaxWidth(), textAlign = TextAlign.Center) }
            }
        }
    }
}

@Composable
private fun LoadingScreen() { Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() } }

@Composable
private fun HomeScreen(dashboard: Dashboard, onStatement: () -> Unit, onLoans: () -> Unit, viewModel: AppViewModel) {
    var deposit by remember { mutableStateOf(false) }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item { Text("Good day, ${dashboard.name}", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item { Card(Modifier.fillMaxWidth(), colors = CardDefaults.cardColors(containerColor = Green)) { Column(Modifier.padding(20.dp)) { Text("Savings balance", color = Color.White.copy(.8f)); Text(money(dashboard.balance), color = Color.White, fontSize = 30.sp, fontWeight = FontWeight.Bold); Text(dashboard.accountNo ?: "No active account", color = Color.White.copy(.8f)) } } }
        item { Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp)) { OutlinedButton(onClick = { deposit = true }, modifier = Modifier.weight(1f)) { Text("M-Pesa deposit") }; OutlinedButton(onClick = onLoans, modifier = Modifier.weight(1f)) { Text("My loans") } } }
        item { Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(16.dp)) { Text("Loans", fontWeight = FontWeight.Bold); Text("${dashboard.loans.size} loan account(s)"); TextButton(onClick = onLoans) { Text("View loans") } } } }
    }
    if (deposit) DepositDialog(viewModel) { deposit = false }
}

@Composable
private fun DepositDialog(viewModel: AppViewModel, onDismiss: () -> Unit) {
    var amount by remember { mutableStateOf("") }; var phone by remember { mutableStateOf("") }
    AlertDialog(onDismissRequest = onDismiss, title = { Text("M-Pesa deposit") }, text = { Column(verticalArrangement = Arrangement.spacedBy(8.dp)) { OutlinedTextField(amount, { amount = it }, label = { Text("Amount (KES)") }, modifier = Modifier.fillMaxWidth()); OutlinedTextField(phone, { phone = it }, label = { Text("Phone (optional)") }, modifier = Modifier.fillMaxWidth()) } }, confirmButton = { TextButton(onClick = { amount.toDoubleOrNull()?.let { viewModel.startStk(it, phone); onDismiss() } }) { Text("Continue") } }, dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } })
}

@Composable
private fun StatementScreen(transactions: List<com.helasacco.mobile.data.Transaction>) {
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item { Text("Statement", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        items(transactions) { tx -> Card(Modifier.fillMaxWidth()) { Row(Modifier.padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) { Column(Modifier.weight(1f)) { Text(tx.description, fontWeight = FontWeight.Bold); Text("${tx.date} • ${tx.channel}", color = Color.Gray, fontSize = 12.sp) }; Text(money(tx.amount), fontWeight = FontWeight.Bold, color = if (tx.type == "deposit") Green else Color(0xFFB42318)) } } } }
    }
}

@Composable
private fun LoansScreen(loans: List<LoanSummary>, viewModel: AppViewModel) {
    var applying by remember { mutableStateOf(false) }
    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item { Text("Loans", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold) }
        item { Button(onClick = { viewModel.loadProducts(); applying = true }) { Text("Apply for a loan") } }
        items(loans) { loan -> Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(16.dp)) { Text(loan.loanNo, fontWeight = FontWeight.Bold); Text("Outstanding: ${money(loan.outstanding)}"); Text("Status: ${loan.status}"); Text(loan.purpose) } } }
    }
    if (applying) LoanApplicationDialog(viewModel) { applying = false }
}

@Composable
private fun LoanApplicationDialog(viewModel: AppViewModel, onDismiss: () -> Unit) {
    val products by viewModel.products.collectAsStateWithLifecycle()
    var amount by remember { mutableStateOf("") }; var term by remember { mutableStateOf("") }; var purpose by remember { mutableStateOf("") }; var selected by remember { mutableStateOf<String?>(null) }
    AlertDialog(onDismissRequest = onDismiss, title = { Text("Loan application") }, text = { Column(verticalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.verticalScroll(rememberScrollState())) { products?.products?.forEach { product -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(selected == product.id, { selected = product.id }); Text(product.name) } }; OutlinedTextField(amount, { amount = it }, label = { Text("Amount (KES)") }, modifier = Modifier.fillMaxWidth()); OutlinedTextField(term, { term = it }, label = { Text("Term (months)") }, modifier = Modifier.fillMaxWidth()); OutlinedTextField(purpose, { purpose = it }, label = { Text("Purpose") }, modifier = Modifier.fillMaxWidth()) } }, confirmButton = { TextButton(onClick = { val a = amount.toDoubleOrNull(); val t = term.toIntOrNull(); if (a != null && t != null) { viewModel.applyLoan(a, t, purpose, selected); onDismiss() } }) { Text("Submit") } }, dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } })
}

@Composable
private fun ProfileScreen(dashboard: Dashboard?, viewModel: AppViewModel) {
    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("Profile", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) { Text(dashboard?.name ?: "Member", fontWeight = FontWeight.Bold); Text("Member no: ${dashboard?.memberNo ?: "-"}"); Text("Phone: ${dashboard?.phone ?: "-"}"); Text("KYC: ${dashboard?.kycStatus ?: "-"}") } }
        OutlinedButton(onClick = { viewModel.logout() }, modifier = Modifier.fillMaxWidth()) { Text("Sign out") }
    }
}

private fun money(value: Double): String = "KES " + java.text.NumberFormat.getNumberInstance(Locale.forLanguageTag("en-KE")).format(value)
