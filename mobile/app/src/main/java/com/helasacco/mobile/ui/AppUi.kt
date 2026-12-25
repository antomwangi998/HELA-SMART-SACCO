package com.helasacco.mobile.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.animation.core.tween
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AccountBalance
import androidx.compose.material.icons.outlined.AccountCircle
import androidx.compose.material.icons.outlined.Refresh
import androidx.compose.material.icons.outlined.Payments
import androidx.compose.material.icons.outlined.CreditScore
import androidx.compose.material.icons.outlined.Analytics
import androidx.compose.material.icons.outlined.Groups
import androidx.compose.material.icons.outlined.Home
import androidx.compose.material.icons.outlined.Inbox
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.PointOfSale
import androidx.compose.material.icons.outlined.Savings
import androidx.compose.material.icons.outlined.Tune
import androidx.compose.material.icons.outlined.ReceiptLong
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.helasacco.mobile.data.*
import java.math.BigDecimal
import java.util.Locale

internal val HelaGreen = Color(0xFF087F5B)
internal val Forest = Color(0xFF064E3B)
internal val Mint = Color(0xFFD8F3E8)
internal val Canvas = Color(0xFFF1F6F4)
internal val Muted = Color(0xFF6D817B)
private val Ink = Color(0xFF172B26)

private data class Tab(val title: String, val key: String)

@Composable
fun HelaApp(viewModel: AppViewModel) {
    val signedIn by viewModel.isLoggedIn.collectAsStateWithLifecycle()
    val user by viewModel.user.collectAsStateWithLifecycle()
    val busy by viewModel.busy.collectAsStateWithLifecycle()
    val error by viewModel.error.collectAsStateWithLifecycle()

    MaterialTheme(colorScheme = lightColorScheme(primary = HelaGreen, secondary = Forest, background = Canvas, surface = Color.White, surfaceVariant = Mint)) {
        when {
            !signedIn -> AuthScreen(viewModel, busy, error)
            user == null -> LoadingPanel()
            viewModel.needsPasswordChange -> PasswordChangeScreen(viewModel, busy, error)
            else -> MainShell(viewModel, user!!)
        }
    }
}

@Composable
private fun AuthScreen(viewModel: AppViewModel, busy: Boolean, error: String?) {
    var register by remember { mutableStateOf(false) }
    var identifier by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var first by remember { mutableStateOf("") }
    var last by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var idNumber by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }

    Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Forest, HelaGreen, Color(0xFF53B98F))))) {
        FloatingOrbs()
        Column(
            Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Spacer(Modifier.height(52.dp))
            Surface(shape = CircleShape, color = Color.White.copy(alpha = .14f), border = BorderStroke(1.dp, Color.White.copy(alpha = .32f))) {
                Box(Modifier.size(78.dp), Alignment.Center) {
                    Text("H", color = Color.White, fontWeight = FontWeight.Black, fontSize = 42.sp)
                }
            }
            Spacer(Modifier.height(12.dp))
            Text("HELA SMART", color = Color.White, fontSize = 28.sp, fontWeight = FontWeight.Bold, letterSpacing = 1.8.sp)
            Text("Your cooperative, closer.", color = Color.White.copy(alpha = .82f))
            Spacer(Modifier.height(28.dp))
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(22.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text(if (register) "Become a member" else "Welcome back", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
                    Text(if (register) "Start your HELA membership application." else "Sign in to manage your HELA account.", color = Muted)
                    if (register) {
                        HelaField(first, { first = it }, "First name")
                        HelaField(last, { last = it }, "Last name")
                        HelaField(phone, { phone = it }, "Mobile number", KeyboardType.Phone)
                        HelaField(idNumber, { idNumber = it }, "National ID")
                        HelaField(email, { email = it }, "Email (optional)", KeyboardType.Email)
                        HelaField(password, { password = it }, "Password (12+ characters)", password = true)
                    } else {
                        HelaField(identifier, { identifier = it }, "Phone or username")
                        HelaField(password, { password = it }, "Password", password = true)
                    }
                    HelaActionButton(
                        onClick = {
                            if (register) viewModel.register(first, last, phone, idNumber, email, password)
                            else viewModel.login(identifier, password)
                        },
                        enabled = !busy && if (register) first.isNotBlank() && last.isNotBlank() && phone.isNotBlank() && idNumber.isNotBlank() && password.length >= 12 else identifier.isNotBlank() && password.isNotBlank(),
                        modifier = Modifier.fillMaxWidth().height(50.dp),
                        shape = RoundedCornerShape(15.dp),
                    ) {
                        if (busy) CircularProgressIndicator(Modifier.size(20.dp), color = Color.White, strokeWidth = 2.dp)
                        else Text(if (register) "Create membership" else "Sign in", fontWeight = FontWeight.SemiBold)
                    }
                    HelaTextAction(onClick = { register = !register; password = ""; viewModel.clearError() }, modifier = Modifier.align(Alignment.CenterHorizontally)) {
                        Text(if (register) "Already registered? Sign in" else "New to HELA? Join now")
                    }
                    error?.let { InlineError(it) }
                }
            }
            Spacer(Modifier.height(28.dp))
            Text("Secure access to your SACCO services", color = Color.White.copy(alpha = .82f), style = MaterialTheme.typography.labelMedium)
            Spacer(Modifier.height(28.dp))
        }
    }
}

@Composable
private fun PasswordChangeScreen(viewModel: AppViewModel, busy: Boolean, error: String?) {
    var old by remember { mutableStateOf("") }
    var new by remember { mutableStateOf("") }
    var confirm by remember { mutableStateOf("") }
    Box(Modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Forest, HelaGreen, Mint))), Alignment.Center) {
        GlassPanel(Modifier.fillMaxWidth().padding(20.dp)) {
            Column(Modifier.padding(24.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text("Set a new password", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
                Text("Update your temporary password to continue.", color = Muted)
                HelaField(old, { old = it }, "Current password", password = true)
                HelaField(new, { new = it }, "New password (12+ characters)", password = true)
                HelaField(confirm, { confirm = it }, "Confirm new password", password = true)
                HelaActionButton(
                    onClick = { viewModel.changePassword(old, new) },
                    enabled = !busy && old.isNotBlank() && new.length >= 12 && new == confirm && new != old,
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Update password") }
                error?.let { InlineError(it) }
            }
        }
    }
}

@Composable
private fun MainShell(viewModel: AppViewModel, user: User) {
    val tabs = remember(user.role) {
        if (user.role == "member") listOf(
            Tab("Home", "home"), Tab("Activity", "activity"), Tab("Loans", "member_loans"),
            Tab("Wealth", "wealth"), Tab("Profile", "profile"),
        ) else buildList {
            add(Tab("Overview", "overview"))
            if (user.role != "auditor") add(Tab("Members", "members"))
            if (viewModel.canUseLoans) add(Tab("Credit", "staff_loans"))
            if (viewModel.canUseTeller) add(Tab("Teller", "teller"))
            if (viewModel.canManageProducts || viewModel.canManageBranches || viewModel.canReadAccounting) add(Tab("Control", "control"))
            add(Tab("Profile", "profile"))
        }
    }
    var selected by remember(user.role) { mutableIntStateOf(0) }
    val dashboard by viewModel.dashboard.collectAsStateWithLifecycle()
    val statement by viewModel.statement.collectAsStateWithLifecycle()
    val memberLoans by viewModel.memberLoans.collectAsStateWithLifecycle()
    val busy by viewModel.busy.collectAsStateWithLifecycle()
    val error by viewModel.error.collectAsStateWithLifecycle()
    val notice by viewModel.notice.collectAsStateWithLifecycle()
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(error, notice) {
        val message = error ?: notice
        if (message != null) {
            snackbar.showSnackbar(message)
            if (error != null) viewModel.clearError() else viewModel.clearNotice()
        }
    }

    Scaffold(
        containerColor = Canvas,
        topBar = {
            Surface(color = Color.White.copy(alpha = .86f), shadowElevation = 4.dp) {
                Row(
                    Modifier.fillMaxWidth().statusBarsPadding().padding(horizontal = 16.dp, vertical = 9.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Surface(shape = RoundedCornerShape(14.dp), color = Mint, border = BorderStroke(1.dp, Color.White.copy(alpha = .9f))) {
                        Box(Modifier.size(42.dp), Alignment.Center) { Icon(Icons.Outlined.AccountBalance, contentDescription = "HELA", tint = Forest, modifier = Modifier.size(23.dp)) }
                    }
                    Column(Modifier.weight(1f).padding(start = 10.dp)) {
                        Text(tabs.getOrNull(selected)?.title ?: "HELA", fontWeight = FontWeight.Bold)
                        Text(user.fullName, color = Muted, style = MaterialTheme.typography.labelSmall, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    }
                    HelaTextAction(onClick = viewModel::refresh) { Icon(Icons.Outlined.Refresh, contentDescription = null, modifier = Modifier.size(17.dp)); Spacer(Modifier.width(4.dp)); Text("Refresh") }
                }
            }
        },
        bottomBar = {
            Surface(
                modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 7.dp),
                shape = RoundedCornerShape(25.dp),
                color = Color.White.copy(alpha = .86f),
                shadowElevation = 12.dp,
                border = BorderStroke(1.dp, Color.White.copy(alpha = .95f)),
            ) {
            NavigationBar(containerColor = Color.Transparent, tonalElevation = 0.dp) {
                tabs.forEachIndexed { index, tab ->
                    NavigationBarItem(
                        selected = selected == index,
                        onClick = { selected = index },
                        icon = {
                            val icon = when (tab.key) {
                                "home", "overview" -> Icons.Outlined.Home
                                "activity" -> Icons.Outlined.ReceiptLong
                                "members" -> Icons.Outlined.Groups
                                "member_loans", "staff_loans" -> Icons.Outlined.AccountBalance
                                "wealth" -> Icons.Outlined.Savings
                                "teller" -> Icons.Outlined.PointOfSale
                                "control" -> Icons.Outlined.Tune
                                else -> Icons.Outlined.Person
                            }
                            val scale by androidx.compose.animation.core.animateFloatAsState(
                                targetValue = if (selected == index) 1.12f else 1f,
                                animationSpec = androidx.compose.animation.core.spring(dampingRatio = 0.62f, stiffness = 420f),
                                label = "nav-icon-scale",
                            )
                            Icon(icon, contentDescription = tab.title, modifier = Modifier.scale(scale))
                        },
                        label = { Text(tab.title, maxLines = 1) },
                    )
                }
            }
            }
        },
        snackbarHost = { SnackbarHost(snackbar) },
    ) { padding ->
        Box(
            Modifier.fillMaxSize()
                .background(Brush.verticalGradient(listOf(Color(0xFFF7FBF9), Canvas, Color(0xFFE6F2EC))))
                .padding(padding),
        ) {
            FloatingOrbs(subtle = true)
            Column(Modifier.fillMaxSize()) {
                if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
                AnimatedContent(
                    targetState = tabs.getOrNull(selected)?.key ?: "overview",
                    transitionSpec = {
                        (fadeIn(tween(190)) + slideInHorizontally(tween(190)) { it / 14 }) togetherWith
                            (fadeOut(tween(130)) + slideOutHorizontally(tween(130)) { -it / 14 })
                    },
                    label = "hela-screen-transition",
                ) { destination ->
                    when (destination) {
                        "home" -> dashboard?.let { MemberHome(it, viewModel) { selected = tabs.indexOfFirst { item -> item.key == "member_loans" } } } ?: LoadingPanel()
                        "activity" -> statement?.let { MemberStatement(it.transactions) } ?: LoadingPanel()
                        "member_loans" -> memberLoans?.let { MemberLoans(it.loans, viewModel) } ?: LoadingPanel()
                        "wealth" -> MemberWealth(viewModel)
                        "profile" -> if (user.role == "member") MemberProfile(user, dashboard, viewModel) else StaffScreens(viewModel, user, "profile")
                        else -> StaffScreens(viewModel, user, destination)
                    }
                }
            }
        }
    }
}

@Composable
private fun MemberHome(dashboard: Dashboard, viewModel: AppViewModel, openLoans: () -> Unit) {
    val paymentId by viewModel.paymentId.collectAsStateWithLifecycle()
    val paymentStatus by viewModel.paymentStatus.collectAsStateWithLifecycle()
    var showDeposit by remember { mutableStateOf(false) }
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(13.dp)) {
        item {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("KARIBU, ${dashboard.name.substringBefore(' ').uppercase(Locale.getDefault())}", color = Muted, style = MaterialTheme.typography.labelLarge, letterSpacing = 1.2.sp)
                Text("Your money, in good company.", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
            }
        }
        item { BalanceCard(dashboard.balance, dashboard.accountNo ?: "No active savings account") }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                HelaSecondaryButton(onClick = { showDeposit = true }, modifier = Modifier.weight(1f), shape = RoundedCornerShape(15.dp)) { Text("M-Pesa deposit") }
                HelaSecondaryButton(onClick = openLoans, modifier = Modifier.weight(1f), shape = RoundedCornerShape(15.dp)) { Icon(Icons.Outlined.CreditScore, contentDescription = null); Spacer(Modifier.width(5.dp)); Text("Loan services") }
            }
        }
        if (dashboard.kycStatus != "verified") {
            item {
                GlassPanel(Modifier.fillMaxWidth()) {
                    Row(Modifier.padding(15.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("Membership verification", fontWeight = FontWeight.SemiBold)
                            Text("Your KYC status is ${dashboard.kycStatus}. Visit a HELA branch to complete verification.", color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(dashboard.kycStatus)
                    }
                }
            }
        }
        item { SectionTitle("Your loans", "${dashboard.loans.size} records") }
        if (dashboard.loans.isEmpty()) item { EmptyPanel("No loan records yet", "Your applications will appear here.") }
        items(dashboard.loans.take(4), key = { it.id }) { loan ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(loan.loanNo, Modifier.weight(1f), fontWeight = FontWeight.Bold)
                        StatusTag(loan.status)
                    }
                    Text("Outstanding  ${formatMoney(loan.outstanding)}", color = Forest, fontWeight = FontWeight.SemiBold)
                    Text(loan.purpose, color = Muted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
        if (paymentId != null) {
            item {
                GlassPanel(Modifier.fillMaxWidth()) {
                    Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("M-Pesa request", fontWeight = FontWeight.SemiBold)
                            Text(paymentStatus?.get("status")?.toString() ?: "Awaiting confirmation", color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        HelaTextAction(onClick = viewModel::checkPayment) { Text("Check status") }
                    }
                }
            }
        }
    }
    if (showDeposit) {
        AmountDialog("M-Pesa deposit", "Enter an amount and approve the prompt on your phone.", phoneField = true, onDismiss = { showDeposit = false }) { amount, phone ->
            viewModel.startStk(amount, phone)
            showDeposit = false
        }
    }
}

@Composable
private fun BalanceCard(balance: Double, accountNo: String) {
    Box(Modifier.fillMaxWidth().clip(RoundedCornerShape(26.dp)).background(Brush.linearGradient(listOf(Color(0xFF0A7354), Forest, Color(0xFF108B63))))) {
        Column(Modifier.padding(22.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Text("TOTAL SAVINGS", color = Color.White.copy(alpha = .78f), style = MaterialTheme.typography.labelLarge, letterSpacing = 1.3.sp)
            Text(formatMoney(balance), color = Color.White, fontSize = 32.sp, fontWeight = FontWeight.Bold)
            Surface(color = Color.White.copy(alpha = .16f), shape = RoundedCornerShape(30.dp)) {
                Text(accountNo, Modifier.padding(horizontal = 11.dp, vertical = 5.dp), color = Color.White, style = MaterialTheme.typography.labelMedium)
            }
        }
        Surface(Modifier.align(Alignment.TopEnd).offset(x = 38.dp, y = (-32).dp).size(145.dp), shape = CircleShape, color = Color.White.copy(alpha = .08f)) {}
        Surface(Modifier.align(Alignment.BottomEnd).offset(x = 22.dp, y = 44.dp).size(108.dp), shape = CircleShape, color = Color.White.copy(alpha = .08f)) {}
    }
}

@Composable
private fun MemberStatement(transactions: List<Transaction>) {
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
        item { PageTitle("Account activity", "A recent view of your posted transactions.") }
        if (transactions.isEmpty()) item { EmptyPanel("Nothing here yet", "Transactions will appear here when posted.") }
        items(transactions, key = { it.id }) { tx ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Surface(shape = CircleShape, color = if (tx.type == "deposit") Mint else Color(0xFFFFECEB)) {
                        Box(Modifier.size(40.dp), Alignment.Center) {
                            Text(if (tx.type == "deposit") "+" else "−", color = if (tx.type == "deposit") Forest else Color(0xFFB42318), fontSize = 22.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    Column(Modifier.weight(1f).padding(horizontal = 11.dp)) {
                        Text(tx.description, maxLines = 1, overflow = TextOverflow.Ellipsis, fontWeight = FontWeight.SemiBold)
                        Text("${tx.date.take(10)} · ${tx.channel} · ${tx.accountNo}", color = Muted, style = MaterialTheme.typography.labelSmall)
                    }
                    Text(formatMoney(tx.amount), color = if (tx.type == "deposit") Forest else Color(0xFFB42318), fontWeight = FontWeight.Bold)
                }
            }
        }
    }
}

@Composable
private fun MemberLoans(loans: List<LoanSummary>, viewModel: AppViewModel) {
    val products by viewModel.memberProducts.collectAsStateWithLifecycle()
    val schedule by viewModel.memberSchedule.collectAsStateWithLifecycle()
    var showApply by remember { mutableStateOf(false) }
    var selected by remember { mutableStateOf<LoanSummary?>(null) }
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { PageTitle("Loans", "Apply, track repayment progress and review your schedule.") }
        item {
            HelaActionButton(onClick = { viewModel.loadLoanProducts(); showApply = true }, modifier = Modifier.fillMaxWidth().height(48.dp), shape = RoundedCornerShape(15.dp)) { Icon(Icons.Outlined.CreditScore, contentDescription = null); Spacer(Modifier.width(7.dp)); Text("Start an application") }
        }
        if (loans.isEmpty()) item { EmptyPanel("No loans", "When you apply, your loan status will show here.") }
        items(loans, key = { it.id }) { loan ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text(loan.loanNo, fontWeight = FontWeight.Bold)
                            Text(loan.purpose, color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(loan.status)
                    }
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        MoneyMetric("Requested", loan.amount)
                        MoneyMetric("Outstanding", loan.outstanding)
                        Column {
                            Text("Next due", color = Muted, style = MaterialTheme.typography.labelSmall)
                            Text(loan.nextDue?.take(10) ?: "—", fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.bodySmall)
                        }
                    }
                    if (loan.status in setOf("active", "overdue", "approved")) {
                        HelaTextAction(onClick = { selected = loan; viewModel.loadMemberSchedule(loan.id) }) { Icon(Icons.Outlined.ReceiptLong, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("View repayment schedule") }
                    }
                }
            }
        }
    }
    if (showApply) LoanApplyDialog(products?.products.orEmpty(), { showApply = false }) { amount, months, purpose, productId ->
        viewModel.applyMemberLoan(amount, months, purpose, productId)
        showApply = false
    }
    selected?.let { loan ->
        val rows = schedule?.installments.orEmpty()
        AlertDialog(
            onDismissRequest = { selected = null },
            title = { Text("Schedule · ${loan.loanNo}") },
            text = {
                if (rows.isEmpty()) Text("Schedule is unavailable until approval.")
                else Column(Modifier.heightIn(max = 400.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    rows.forEach { row ->
                        GlassPanel(Modifier.fillMaxWidth()) {
                            Row(Modifier.padding(11.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                                Column(Modifier.weight(1f)) {
                                    Text("Installment ${row.number}", fontWeight = FontWeight.SemiBold)
                                    Text(row.dueDate.take(10), color = Muted, style = MaterialTheme.typography.labelSmall)
                                }
                                Column(horizontalAlignment = Alignment.End) {
                                    Text(formatMoney(row.amount), fontWeight = FontWeight.SemiBold)
                                    Text("${formatMoney(row.paid)} paid · ${row.status}", color = Muted, style = MaterialTheme.typography.labelSmall)
                                }
                            }
                        }
                    }
                }
            },
            confirmButton = { HelaTextAction(onClick = { selected = null }) { Text("Done") } },
        )
    }
}

@Composable
private fun LoanApplyDialog(
    products: List<LoanProduct>,
    onDismiss: () -> Unit,
    onSubmit: (BigDecimal, Int, String, String?) -> Unit,
) {
    var selected by remember(products) { mutableStateOf(products.singleOrNull()?.id) }
    var amount by remember { mutableStateOf("") }
    var months by remember { mutableStateOf("") }
    var purpose by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Loan application") },
        text = {
            Column(Modifier.heightIn(max = 440.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                if (products.isEmpty()) Text("No active loan products are available.", color = Muted)
                products.forEach { product ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        RadioButton(selected == product.id, { selected = product.id })
                        Column {
                            Text(product.name, fontWeight = FontWeight.SemiBold)
                            Text("${product.interestRate}% · ${formatMoney(product.minAmount)}–${formatMoney(product.maxAmount)} · up to ${product.maxTermMonths} months", color = Muted, style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
                HelaField(amount, { amount = it }, "Amount (KES)", KeyboardType.Decimal)
                HelaField(months, { months = it }, "Term (months)", KeyboardType.Number)
                HelaField(purpose, { purpose = it }, "Purpose")
                Text("Approval is subject to SACCO review.", color = Muted, style = MaterialTheme.typography.labelSmall)
            }
        },
        confirmButton = {
            HelaTextAction(onClick = {
                val value = amount.toBigDecimalOrNull()
                val term = months.toIntOrNull()
                val product = products.firstOrNull { it.id == selected }
                if (value != null && value > BigDecimal.ZERO && term != null && term > 0 && purpose.trim().length >= 5 && product != null &&
                    value >= BigDecimal.valueOf(product.minAmount) && value <= BigDecimal.valueOf(product.maxAmount) && term <= product.maxTermMonths
                ) onSubmit(value, term, purpose.trim(), product.id)
            }) { Text("Submit") }
        },
        dismissButton = { HelaTextAction(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
private fun MemberWealth(viewModel: AppViewModel) {
    val investments by viewModel.investments.collectAsStateWithLifecycle()
    val list = investments?.investments.orEmpty()
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { PageTitle("Savings & investments", "Your shares and fixed-deposit accounts.") }
        if (list.isEmpty()) item { EmptyPanel("No investment accounts", "Visit a HELA branch to learn about shares or fixed deposits.") }
        items(list, key = { it.id }) { investment ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text(investment.name, fontWeight = FontWeight.Bold)
                            Text(investment.type, color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(investment.status)
                    }
                    Text(formatMoney(investment.principal), color = Forest, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                    Text("${investment.rate}% annual rate · Maturity ${investment.maturity ?: "—"}", color = Muted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}

@Composable
private fun MemberProfile(user: User, dashboard: Dashboard?, viewModel: AppViewModel) {
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item { PageTitle("Your profile", "Account details and secure access.") }
        item {
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Text(user.fullName, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                    ProfileRow("Username", user.username)
                    ProfileRow("Role", user.role.replace('_', ' '))
                    ProfileRow("Phone", user.phone ?: dashboard?.phone ?: "Not set")
                    ProfileRow("Email", user.email ?: dashboard?.email ?: "Not set")
                    dashboard?.let {
                        ProfileRow("Member number", it.memberNo)
                        ProfileRow("KYC", it.kycStatus)
                    }
                }
            }
        }
        item { HelaSecondaryButton(onClick = viewModel::logout, modifier = Modifier.fillMaxWidth().height(48.dp)) { Text("Sign out") } }
    }
}

@Composable
private fun AmountDialog(
    title: String,
    subtitle: String,
    phoneField: Boolean = false,
    onDismiss: () -> Unit,
    onSubmit: (BigDecimal, String) -> Unit,
) {
    var amount by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(subtitle, color = Muted)
                HelaField(amount, { amount = it }, "Amount (KES)", KeyboardType.Decimal)
                if (phoneField) HelaField(phone, { phone = it }, "Phone (optional)", KeyboardType.Phone)
            }
        },
        confirmButton = {
            HelaTextAction(onClick = {
                amount.toBigDecimalOrNull()?.takeIf { it > BigDecimal.ZERO && it.scale() <= 2 }?.let { onSubmit(it, phone) }
            }) { Text("Continue") }
        },
        dismissButton = { HelaTextAction(onClick = onDismiss) { Text("Cancel") } },
    )
}

@Composable
internal fun HelaActionButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, shape: Shape = RoundedCornerShape(16.dp), content: @Composable RowScope.() -> Unit) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by androidx.compose.animation.core.animateFloatAsState(if (pressed) .965f else 1f, androidx.compose.animation.core.spring(dampingRatio = .58f, stiffness = 520f), label = "hela-button-press")
    Button(onClick = onClick, modifier = modifier.scale(scale), enabled = enabled, interactionSource = interaction, shape = shape, contentPadding = PaddingValues(horizontal = 18.dp, vertical = 12.dp), content = content)
}

@Composable
internal fun HelaSecondaryButton(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, shape: Shape = RoundedCornerShape(16.dp), content: @Composable RowScope.() -> Unit) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by androidx.compose.animation.core.animateFloatAsState(if (pressed) .965f else 1f, androidx.compose.animation.core.spring(dampingRatio = .58f, stiffness = 520f), label = "hela-secondary-press")
    OutlinedButton(onClick = onClick, modifier = modifier.scale(scale), enabled = enabled, interactionSource = interaction, shape = shape, border = BorderStroke(1.dp, Forest.copy(alpha = .30f)), contentPadding = PaddingValues(horizontal = 16.dp, vertical = 11.dp), content = content)
}

@Composable
internal fun HelaTextAction(onClick: () -> Unit, modifier: Modifier = Modifier, enabled: Boolean = true, content: @Composable RowScope.() -> Unit) {
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by androidx.compose.animation.core.animateFloatAsState(if (pressed) .94f else 1f, androidx.compose.animation.core.spring(dampingRatio = .55f, stiffness = 560f), label = "hela-text-press")
    TextButton(onClick = onClick, modifier = modifier.scale(scale), enabled = enabled, interactionSource = interaction, content = content)
}

@Composable
internal fun GlassPanel(modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(24.dp)
    Surface(
        modifier = modifier.animateContentSize(),
        shape = shape,
        color = Color.White.copy(alpha = .70f),
        tonalElevation = 1.dp,
        shadowElevation = 7.dp,
        border = BorderStroke(1.dp, Color.White.copy(alpha = .94f)),
    ) {
        Column(
            Modifier.background(
                Brush.linearGradient(
                    listOf(Color.White.copy(alpha = .38f), Color(0xFFE8F7F0).copy(alpha = .34f), Color.White.copy(alpha = .16f)),
                ),
            ),
            content = content,
        )
    }
}

@Composable
internal fun HelaField(
    value: String,
    onValueChange: (String) -> Unit,
    label: String,
    keyboardType: KeyboardType = KeyboardType.Text,
    password: Boolean = false,
    singleLine: Boolean = true,
    modifier: Modifier = Modifier,
) {
    OutlinedTextField(
        value = value,
        onValueChange = onValueChange,
        label = { Text(label) },
        modifier = modifier.fillMaxWidth(),
        keyboardOptions = KeyboardOptions(keyboardType = keyboardType),
        visualTransformation = if (password) PasswordVisualTransformation() else androidx.compose.ui.text.input.VisualTransformation.None,
        singleLine = singleLine,
        shape = RoundedCornerShape(17.dp),
        colors = OutlinedTextFieldDefaults.colors(focusedBorderColor = Forest.copy(alpha = .75f), unfocusedBorderColor = Forest.copy(alpha = .20f), focusedContainerColor = Color.White.copy(alpha = .50f), unfocusedContainerColor = Color.White.copy(alpha = .35f)),
    )
}

@Composable
internal fun FloatingOrbs(subtle: Boolean = false) {
    val alpha = if (subtle) .13f else .09f
    Box(Modifier.fillMaxSize()) {
        Surface(Modifier.align(Alignment.TopEnd).offset(x = 50.dp, y = 86.dp).size(180.dp), shape = CircleShape, color = Color.White.copy(alpha = alpha)) {}
        Surface(Modifier.align(Alignment.BottomStart).offset(x = (-65).dp, y = 65.dp).size(200.dp), shape = CircleShape, color = Mint.copy(alpha = alpha)) {}
    }
}

@Composable
internal fun PageTitle(title: String, subtitle: String) {
    Column(Modifier.padding(bottom = 5.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
        Text(title, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, color = Color(0xFF123D31))
        Text(subtitle, color = Muted, style = MaterialTheme.typography.bodyMedium)
    }
}

@Composable
internal fun SectionTitle(title: String, subtitle: String) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text(title, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        Text(subtitle, color = Muted, style = MaterialTheme.typography.labelSmall)
    }
}

@Composable
internal fun StatusTag(status: String) {
    val value = status.lowercase()
    val color = when (value) {
        "approved", "active", "verified", "success", "balanced", "paid" -> Forest
        "pending", "overdue", "partial", "review" -> Color(0xFF966800)
        "rejected", "failed", "closed", "inactive", "check" -> Color(0xFFB42318)
        else -> Color(0xFF355C7D)
    }
    Surface(shape = RoundedCornerShape(30.dp), color = color.copy(alpha = .1f)) {
        Text(status.replace('_', ' ').replaceFirstChar { it.uppercase() }, Modifier.padding(horizontal = 9.dp, vertical = 5.dp), color = color, style = MaterialTheme.typography.labelSmall, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
internal fun EmptyPanel(title: String, subtitle: String) {
    GlassPanel(Modifier.fillMaxWidth()) {
        Column(Modifier.fillMaxWidth().padding(22.dp), horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Surface(shape = CircleShape, color = Mint.copy(alpha = .78f)) { Box(Modifier.size(48.dp), contentAlignment = Alignment.Center) { Icon(Icons.Outlined.Inbox, contentDescription = null, tint = Forest, modifier = Modifier.size(24.dp)) } }
            Text(title, fontWeight = FontWeight.SemiBold)
            Text(subtitle, color = Muted, textAlign = TextAlign.Center, style = MaterialTheme.typography.bodySmall)
        }
    }
}

@Composable
internal fun LoadingPanel() {
    Box(Modifier.fillMaxSize().background(Canvas), Alignment.Center) { CircularProgressIndicator() }
}

@Composable
private fun MoneyMetric(label: String, value: Double) {
    Column {
        Text(label, color = Muted, style = MaterialTheme.typography.labelSmall)
        Text(formatMoney(value), fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun ProfileRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = Muted, style = MaterialTheme.typography.bodySmall)
        Text(value, fontWeight = FontWeight.Medium, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun InlineError(message: String) {
    Text(message, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
}

internal fun formatMoney(value: Double): String =
    "KES " + java.text.NumberFormat.getNumberInstance(Locale.forLanguageTag("en-KE")).format(value)
