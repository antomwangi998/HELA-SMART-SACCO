package com.helasacco.mobile.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AccountBalance
import androidx.compose.material.icons.outlined.Assignment
import androidx.compose.material.icons.outlined.FactCheck
import androidx.compose.material.icons.outlined.Groups
import androidx.compose.material.icons.outlined.Search
import androidx.compose.material.icons.outlined.PersonAdd
import androidx.compose.material.icons.outlined.VerifiedUser
import androidx.compose.material.icons.outlined.AccountBalanceWallet
import androidx.compose.material.icons.outlined.ArrowDownward
import androidx.compose.material.icons.outlined.ArrowUpward
import androidx.compose.material.icons.outlined.SwapHoriz
import androidx.compose.material.icons.outlined.AddCircleOutline
import androidx.compose.material.icons.outlined.Schedule
import androidx.compose.material.icons.outlined.Refresh
import androidx.compose.material.icons.outlined.Logout
import androidx.compose.material.icons.outlined.Person
import androidx.compose.material.icons.outlined.CreditScore
import androidx.compose.material.icons.outlined.Business
import androidx.compose.material.icons.outlined.Payments
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.compose.foundation.background
import androidx.compose.ui.graphics.Brush
import com.helasacco.mobile.data.*
import java.math.BigDecimal

@Composable
internal fun StaffScreens(viewModel: AppViewModel, user: User, destination: String) {
    when (destination) {
        "overview" -> StaffOverview(viewModel)
        "members" -> MemberDesk(viewModel)
        "staff_loans" -> CreditDesk(viewModel)
        "teller" -> TellerDesk(viewModel)
        "control" -> ControlDesk(viewModel)
        else -> StaffProfile(user, viewModel)
    }
}

@Composable
private fun StaffOverview(viewModel: AppViewModel) {
    val members by viewModel.members.collectAsStateWithLifecycle()
    val loans by viewModel.staffLoans.collectAsStateWithLifecycle()
    val balance by viewModel.trialBalance.collectAsStateWithLifecycle()
    val pendingKyc = members.count { it.kycStatus == "pending" }
    val waitingLoans = loans.count { it.status == "pending" }
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item { PageTitle("Operations overview", "Work in your permitted branch and role scope.") }
        balance?.let { report ->
            item {
                GlassPanel(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("General ledger", Modifier.weight(1f), fontWeight = FontWeight.Bold)
                            StatusTag(if (report.isBalanced) "Balanced" else "Check")
                        }
                        Text("Debits ${moneyMinor(report.totalDebitsMinor)} · Credits ${moneyMinor(report.totalCreditsMinor)}", color = Muted)
                    }
                }
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                SummaryTile("Members", members.size.toString(), Modifier.weight(1f), "In this view")
                SummaryTile("KYC queue", pendingKyc.toString(), Modifier.weight(1f), "Pending review")
            }
        }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(9.dp)) {
                SummaryTile("Loans", loans.size.toString(), Modifier.weight(1f), "In this view")
                SummaryTile("Applications", waitingLoans.toString(), Modifier.weight(1f), "Awaiting review")
            }
        }
        if (viewModel.canApproveLoan) item {
            HelaSecondaryButton(onClick = viewModel::processOverdue, modifier = Modifier.fillMaxWidth()) { Text("Run overdue loan check") }
        }
        item { Text("Recent member registrations", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
        if (members.isEmpty()) item { EmptyPanel("No registrations yet", "Register a member from the Members tab.") }
        items(members.take(5), key = { it.id }) { MemberCard(it) }
    }
}

@Composable
private fun MemberDesk(viewModel: AppViewModel) {
    val members by viewModel.members.collectAsStateWithLifecycle()
    val accounts by viewModel.accounts.collectAsStateWithLifecycle()
    var query by remember { mutableStateOf("") }
    var showCreate by remember { mutableStateOf(false) }
    var rejectTarget by remember { mutableStateOf<Member?>(null) }
    var openTarget by remember { mutableStateOf<Member?>(null) }
    var accountsFor by remember { mutableStateOf<Member?>(null) }

    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { PageTitle("Member services", "Search, verify and open member accounts.") }
        item {
            Row(horizontalArrangement = Arrangement.spacedBy(7.dp), verticalAlignment = Alignment.CenterVertically) {
                HelaField(query, { query = it }, "Name, member no. or phone", singleLine = true, modifier = Modifier.weight(1f))
                HelaActionButton(onClick = { viewModel.searchMembers(query) }) { Icon(Icons.Outlined.Search, contentDescription = null); Spacer(Modifier.width(6.dp)); Text("Find") }
            }
        }
        item {
            Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                if (viewModel.canCreateMember) HelaActionButton(onClick = { showCreate = true }) { Icon(Icons.Outlined.PersonAdd, contentDescription = null); Spacer(Modifier.width(6.dp)); Text("Register member") }
                HelaSecondaryButton(onClick = { viewModel.searchMembers(query, "pending") }) { Text("Pending KYC") }
                HelaTextAction(onClick = { viewModel.searchMembers(query) }) { Text("Clear") }
            }
        }
        if (members.isEmpty()) item { EmptyPanel("No members found", "Search by name, phone or member number.") }
        items(members, key = { it.id }) { member ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("${member.firstName} ${member.lastName}", fontWeight = FontWeight.Bold)
                            Text("${member.memberNo} · ${member.phone ?: "No phone"}", color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(member.kycStatus)
                    }
                    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                        if (viewModel.canReviewKyc && member.kycStatus != "approved") {
                            HelaActionButton(onClick = { viewModel.reviewKyc(member.id, true) }) { Icon(Icons.Outlined.VerifiedUser, contentDescription = null); Spacer(Modifier.width(5.dp)); Text("Approve KYC") }
                            HelaSecondaryButton(onClick = { rejectTarget = member }) { Text("Return") }
                        }
                        if (viewModel.canReviewKyc) {
                            var confirm by remember { mutableStateOf(false) }
                            val verb = if (member.isActive) "Deactivate" else "Reactivate"
                            HelaTextAction(onClick = { confirm = true }) { Text(verb) }
                            if (confirm) AlertDialog(
                                onDismissRequest = { confirm = false },
                                title = { Text("$verb ${member.firstName}?") },
                                confirmButton = { TextButton(onClick = { confirm = false; viewModel.setMemberActive(member, !member.isActive) }) { Text(verb) } },
                                dismissButton = { TextButton(onClick = { confirm = false }) { Text("Cancel") } },
                            )
                        }
                        if (viewModel.canReviewKyc && member.kycStatus == "approved") PortalAccessButton(viewModel, member)
                        if (viewModel.canUseTeller && member.kycStatus == "approved") {
                            HelaSecondaryButton(onClick = { openTarget = member }) { Text("Open account") }
                            HelaTextAction(onClick = { accountsFor = member; viewModel.loadAccounts(member.id) }) { Text("Accounts") }
                        }
                    }
                    if (accountsFor?.id == member.id) {
                        HorizontalDivider()
                        if (accounts.isEmpty()) Text("No accounts are available.", color = Muted, style = MaterialTheme.typography.bodySmall)
                        var target by remember { mutableStateOf<Account?>(null) }
                        accounts.forEach { account ->
                            AccountRow(account)
                            if (viewModel.canUseTeller) HistoryButton(viewModel, account, viewModel.user.value?.role)
                            HelaTextAction(onClick = { target = account }) { Text(if (account.status == "closed") "Reactivate account" else "Close account") }
                        }
                        target?.let { account ->
                            val reopen = account.status == "closed"
                            var reason by remember { mutableStateOf("") }
                            AlertDialog(
                                onDismissRequest = { target = null },
                                title = { Text("${if (reopen) "Reactivate" else "Close"} ${account.accountNo}?") },
                                text = { HelaField(reason, { reason = it.take(240) }, "Reason (8+ characters)") },
                                confirmButton = { TextButton(enabled = reason.trim().length >= 8, onClick = { viewModel.setAccountOpen(account, reopen, reason); target = null }) { Text("Confirm") } },
                                dismissButton = { TextButton(onClick = { target = null }) { Text("Cancel") } },
                            )
                        }
                    }
                }
            }
        }
    }
    if (showCreate) MemberCreateDialog({ showCreate = false }) {
        viewModel.createMember(it)
        showCreate = false
    }
    rejectTarget?.let { member ->
        TextEntryDialog("Return KYC", "Explain what the member needs to correct.", "Reason", { rejectTarget = null }) { reason ->
            viewModel.reviewKyc(member.id, false, reason)
            rejectTarget = null
        }
    }
    openTarget?.let { member ->
        OpenAccountDialog(member, viewModel, { openTarget = null }) { type, product, amount, maturity ->
            viewModel.openAccount(member.id, type, product, amount, maturity)
            openTarget = null
        }
    }
}

@Composable
private fun TellerDesk(viewModel: AppViewModel) {
    val members by viewModel.members.collectAsStateWithLifecycle()
    val accounts by viewModel.accounts.collectAsStateWithLifecycle()
    var query by remember { mutableStateOf("") }
    var selectedMember by remember { mutableStateOf<Member?>(null) }
    var selectedAccount by remember { mutableStateOf<Account?>(null) }
    var transactionType by remember { mutableStateOf<Boolean?>(null) }
    var transferOpen by remember { mutableStateOf(false) }
    var showMatches by remember { mutableStateOf(false) }
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { PageTitle("Teller desk", "Member deposits, withdrawals and internal transfers.") }
        item {
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    HelaField(query, { query = it; showMatches = true }, "Member name, number or phone")
                    HelaActionButton(onClick = { viewModel.searchMembers(query); showMatches = true }, modifier = Modifier.fillMaxWidth()) { Icon(Icons.Outlined.Search, contentDescription = null); Spacer(Modifier.width(6.dp)); Text("Search member") }
                    if (showMatches) {
                        members.filter { query.isBlank() || "${it.firstName} ${it.lastName} ${it.memberNo} ${it.phone}".contains(query, true) }
                            .take(6).forEach { member ->
                                HelaTextAction(
                                    onClick = {
                                        selectedMember = member
                                        selectedAccount = null
                                        showMatches = false
                                        viewModel.loadAccounts(member.id)
                                    },
                                    modifier = Modifier.fillMaxWidth(),
                                ) {
                                    Text("${member.firstName} ${member.lastName} · ${member.memberNo}", modifier = Modifier.fillMaxWidth())
                                }
                            }
                    }
                }
            }
        }
        selectedMember?.let { member ->
            item { Text("Accounts · ${member.firstName} ${member.lastName}", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold) }
            if (accounts.isEmpty()) item { EmptyPanel("No accounts found", "Open an account from Member services after KYC approval.") }
            items(accounts, key = { it.id }) { account ->
                GlassPanel(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text(account.accountNo, fontWeight = FontWeight.Bold)
                                Text("${account.accountType.replace('_', ' ')} · ${account.status}", color = Muted, style = MaterialTheme.typography.labelSmall)
                            }
                            Text(moneyMinor(account.balanceMinor), color = Leaf, fontWeight = FontWeight.Bold)
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                            HelaActionButton(onClick = { selectedAccount = account; transactionType = false }) { Icon(Icons.Outlined.ArrowDownward, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Deposit") }
                            HelaSecondaryButton(onClick = { selectedAccount = account; transactionType = true }) { Icon(Icons.Outlined.ArrowUpward, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Withdraw") }
                            HelaTextAction(onClick = { selectedAccount = account; transferOpen = true }) { Icon(Icons.Outlined.SwapHoriz, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Transfer") }
                        }
                    }
                }
            }
        }
    }
    selectedAccount?.let { account ->
        transactionType?.let { withdrawal ->
            MoneyEntryDialog(if (withdrawal) "Post withdrawal" else "Post deposit", { transactionType = null }) { amount, description ->
                viewModel.tellerTransaction(account.id, amount, description, withdrawal)
                transactionType = null
            }
        }
        if (transferOpen) TransferEntryDialog(viewModel, { transferOpen = false }) { destination, amount, description ->
            viewModel.transfer(account.id, destination, amount, description)
            transferOpen = false
        }
    }
}

@Composable
private fun CreditDesk(viewModel: AppViewModel) {
    val loans by viewModel.staffLoans.collectAsStateWithLifecycle()
    val members by viewModel.members.collectAsStateWithLifecycle()
    val products by viewModel.products.collectAsStateWithLifecycle()
    val accounts by viewModel.accounts.collectAsStateWithLifecycle()
    val schedule by viewModel.staffSchedule.collectAsStateWithLifecycle()
    var applying by remember { mutableStateOf(false) }
    var approve by remember { mutableStateOf<LoanRecord?>(null) }
    var reject by remember { mutableStateOf<LoanRecord?>(null) }
    var disburse by remember { mutableStateOf<LoanRecord?>(null) }
    var repay by remember { mutableStateOf<LoanRecord?>(null) }
    var scheduleLoan by remember { mutableStateOf<LoanRecord?>(null) }

    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { PageTitle("Credit operations", "Follow applications through approval, disbursement and repayment.") }
        if (viewModel.canApplyStaffLoan) {
            item { HelaActionButton(onClick = { applying = true }, modifier = Modifier.fillMaxWidth()) { Icon(Icons.Outlined.CreditScore, contentDescription = null); Spacer(Modifier.width(6.dp)); Text("Create loan application") } }
        }
        if (loans.isEmpty()) item { EmptyPanel("No loan records", "Applications in your access scope will appear here.") }
        items(loans, key = { it.id }) { loan ->
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Icon(Icons.Outlined.CreditScore, contentDescription = null, tint = Leaf, modifier = Modifier.size(20.dp))
                            Text(loan.loanNo, fontWeight = FontWeight.Bold)
                            Text("${loan.memberName ?: loan.memberNo ?: "Member"} · ${loan.memberNo ?: ""}", color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(loan.status)
                    }
                    Text("Principal ${moneyMinor(loan.principalAmountMinor)} · Outstanding ${moneyMinor(loan.outstandingPrincipalMinor + loan.outstandingInterestMinor)}", color = Leaf, style = MaterialTheme.typography.bodySmall, fontWeight = FontWeight.SemiBold)
                    Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        HelaTextAction(onClick = { scheduleLoan = loan; viewModel.loadStaffSchedule(loan.id) }) { Icon(Icons.Outlined.Schedule, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Schedule") }
                        if (viewModel.canApproveLoan && loan.status == "pending") {
                            HelaActionButton(onClick = { approve = loan }) { Icon(Icons.Outlined.VerifiedUser, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Approve") }
                            HelaSecondaryButton(onClick = { reject = loan }) { Text("Decline") }
                        }
                        if (viewModel.canUseTeller && loan.status == "approved") {
                            HelaActionButton(onClick = { disburse = loan; viewModel.loadAccounts(loan.memberId) }) { Icon(Icons.Outlined.Payments, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Disburse") }
                        }
                        if (viewModel.canUseTeller && loan.status in setOf("active", "overdue")) {
                            HelaSecondaryButton(onClick = { repay = loan; viewModel.loadAccounts(loan.memberId) }) { Text("Record repayment") }
                        }
                    }
                }
            }
        }
    }
    if (applying) StaffLoanDialog(members, products.filter { it.productType == "loan" && it.isActive }, { applying = false }) { member, product, amount, months, purpose ->
        viewModel.createStaffLoan(member, product, amount, months, purpose)
        applying = false
    }
    approve?.let { loan ->
        MoneyEntryDialog("Approve ${loan.loanNo}", { approve = null }, initialHint = "Requested ${moneyMinor(loan.principalAmountMinor)}") { amount, _ ->
            viewModel.reviewLoan(loan.id, amount)
            approve = null
        }
    }
    reject?.let { loan ->
        TextEntryDialog("Decline ${loan.loanNo}", "Provide a reason for the decision.", "Reason", { reject = null }) { reason ->
            viewModel.rejectLoan(loan.id, reason)
            reject = null
        }
    }
    disburse?.let { loan ->
        AccountPickerDialog("Disburse ${loan.loanNo}", accounts, { disburse = null }) { accountId ->
            viewModel.disburseLoan(loan.id, accountId)
            disburse = null
        }
    }
    repay?.let { loan ->
        RepaymentEntryDialog(loan, accounts, { repay = null }) { accountId, amount ->
            viewModel.repayLoan(loan.id, accountId, amount)
            repay = null
        }
    }
    scheduleLoan?.let { loan ->
        AlertDialog(
            onDismissRequest = { scheduleLoan = null },
            title = { Text("Schedule · ${loan.loanNo}") },
            text = {
                val installments = schedule?.installments.orEmpty()
                if (installments.isEmpty()) Text("Schedule is unavailable until approval.")
                else Column(Modifier.heightIn(max = 400.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    installments.forEach { item ->
                        GlassPanel(Modifier.fillMaxWidth()) {
                            Row(Modifier.padding(10.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                                Column(Modifier.weight(1f)) {
                                    Text("Installment ${item.number}", fontWeight = FontWeight.SemiBold)
                                    Text(item.dueDate.take(10), color = Muted, style = MaterialTheme.typography.labelSmall)
                                }
                                Column(horizontalAlignment = Alignment.End) {
                                    Text(moneyMinor(item.principalDueMinor + item.interestDueMinor), fontWeight = FontWeight.SemiBold)
                                    Text("${moneyMinor(item.principalPaidMinor + item.interestPaidMinor)} paid · ${item.status}", color = Muted, style = MaterialTheme.typography.labelSmall)
                                }
                            }
                        }
                    }
                }
            },
            confirmButton = { HelaTextAction(onClick = { scheduleLoan = null }) { Text("Done") } },
        )
    }
}

@Composable
private fun ControlDesk(viewModel: AppViewModel) {
    val products by viewModel.products.collectAsStateWithLifecycle()
    val branches by viewModel.branches.collectAsStateWithLifecycle()
    val balance by viewModel.trialBalance.collectAsStateWithLifecycle()
    var addProduct by remember { mutableStateOf(false) }
    var addBranch by remember { mutableStateOf(false) }
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        item { PageTitle("SACCO control", "Product configuration, branches and accounting control.") }
        if (viewModel.canReadAccounting) {
            item {
                GlassPanel(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Trial balance", Modifier.weight(1f), fontWeight = FontWeight.Bold)
                            balance?.let { StatusTag(if (it.isBalanced) "Balanced" else "Check") }
                            HelaTextAction(onClick = viewModel::refreshAccounting) { Icon(Icons.Outlined.Refresh, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Refresh") }
                        }
                        balance?.let {
                            Text("Debits  ${moneyMinor(it.totalDebitsMinor)}", color = Muted)
                            Text("Credits ${moneyMinor(it.totalCreditsMinor)}", color = Muted)
                            Text("${it.accounts.size} active chart accounts", color = Muted, style = MaterialTheme.typography.labelSmall)
                        } ?: Text("Trial balance is not available.", color = Muted)
                    }
                }
            }
        }
        if (viewModel.canManageProducts) {
            item {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    SectionTitle("Financial products", "${products.size} active")
                    Spacer(Modifier.weight(1f))
                    HelaActionButton(onClick = { addProduct = true }) { Icon(Icons.Outlined.AddCircleOutline, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Add") }
                }
            }
            items(products, key = { it.id }) { product ->
                GlassPanel(Modifier.fillMaxWidth()) {
                    Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.AccountBalance, contentDescription = null, tint = Leaf, modifier = Modifier.padding(end = 12.dp).size(24.dp))
                        Column(Modifier.weight(1f)) {
                            Text(product.productName, fontWeight = FontWeight.Bold)
                            Text("${product.productCode} · ${product.productType.replace('_', ' ')} · ${product.interestRate}% p.a.", color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(if (product.isActive) "Active" else "Inactive")
                    }
                }
            }
        }
        if (viewModel.canManageBranches) {
            item {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    SectionTitle("Branches", "${branches.size} records")
                    Spacer(Modifier.weight(1f))
                    HelaActionButton(onClick = { addBranch = true }) { Icon(Icons.Outlined.AddCircleOutline, contentDescription = null); Spacer(Modifier.width(4.dp)); Text("Add") }
                }
            }
            items(branches, key = { it.id }) { branch ->
                GlassPanel(Modifier.fillMaxWidth()) {
                    Row(Modifier.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Outlined.Business, contentDescription = null, tint = Leaf, modifier = Modifier.padding(end = 12.dp).size(24.dp))
                        Column(Modifier.weight(1f)) {
                            Text(branch.name, fontWeight = FontWeight.Bold)
                            Text("${branch.code} · ${branch.county ?: "County not set"} · ${branch.location ?: "Location not set"}", color = Muted, style = MaterialTheme.typography.bodySmall)
                        }
                        StatusTag(if (branch.isActive) "Active" else "Inactive")
                    }
                }
            }
        }
        val me = viewModel.user.value
        if (me != null && me.role in setOf("super_admin", "admin")) item { StaffAdminSection(viewModel, me) }
    }
    if (addProduct) ProductCreateDialog({ addProduct = false }) { viewModel.createProduct(it); addProduct = false }
    if (addBranch) BranchCreateDialog({ addBranch = false }) { viewModel.createBranch(it); addBranch = false }
}

@Composable
private fun StaffProfile(user: User, viewModel: AppViewModel) {
    LazyColumn(contentPadding = PaddingValues(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item { PageTitle("Staff profile", "Signed-in account and access scope.") }
        item {
            GlassPanel(Modifier.fillMaxWidth()) {
                Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(user.fullName, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                    ProfileLine("Username", user.username)
                    ProfileLine("Role", user.role.replace('_', ' '))
                    ProfileLine("Phone", user.phone ?: "Not set")
                    ProfileLine("Email", user.email ?: "Not set")
                    user.branchId?.let { ProfileLine("Branch ID", it) }
                }
            }
        }
        item { HelaSecondaryButton(onClick = viewModel::logout, modifier = Modifier.fillMaxWidth()) { Text("Sign out") } }
    }
}

@Composable
private fun MemberCreateDialog(onDismiss: () -> Unit, onSubmit: (CreateMemberRequest) -> Unit) {
    var first by remember { mutableStateOf("") }
    var last by remember { mutableStateOf("") }
    var other by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var id by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var county by remember { mutableStateOf("") }
    FormDialog("Register member", onDismiss, content = {
        HelaField(first, { first = it }, "First name")
        HelaField(last, { last = it }, "Last name")
        HelaField(other, { other = it }, "Other names")
        HelaField(phone, { phone = it }, "Phone", KeyboardType.Phone)
        HelaField(id, { id = it }, "National ID (optional)")
        HelaField(email, { email = it }, "Email (optional)", KeyboardType.Email)
        HelaField(county, { county = it }, "County")
    }, submit = {
        if (first.isNotBlank() && last.isNotBlank() && phone.isNotBlank()) {
            onSubmit(CreateMemberRequest(first.trim(), last.trim(), other.trim().ifBlank { null }, id.trim().ifBlank { null }, phone.trim(), email.trim().ifBlank { null }, county.trim().ifBlank { null }))
        }
    })
}

@Composable
private fun OpenAccountDialog(
    member: Member,
    viewModel: AppViewModel,
    onDismiss: () -> Unit,
    onSubmit: (String, String?, BigDecimal, String?) -> Unit,
) {
    val products by viewModel.products.collectAsStateWithLifecycle()
    var type by remember { mutableStateOf("savings") }
    var productId by remember { mutableStateOf<String?>(null) }
    var amount by remember { mutableStateOf("0") }
    var maturity by remember { mutableStateOf("") }
    val options = products.filter { it.productType == type && it.isActive }
    FormDialog("Open account", onDismiss, content = {
        Text("${member.firstName} ${member.lastName} · ${member.memberNo}", color = Muted)
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            listOf("savings", "shares", "fixed_deposit").forEach { option ->
                FilterChip(type == option, { type = option; productId = null }, label = { Text(option.replace('_', ' ')) })
            }
        }
        options.forEach { product ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                RadioButton(productId == product.id, { productId = product.id })
                Column {
                    Text(product.productName)
                    Text("Opening minimum ${moneyMinor(product.minOpeningBalanceMinor)}", color = Muted, style = MaterialTheme.typography.labelSmall)
                }
            }
        }
        HelaField(amount, { amount = it }, "Initial deposit (KES)", KeyboardType.Decimal)
        if (type == "fixed_deposit") HelaField(maturity, { maturity = it }, "Maturity date (YYYY-MM-DD)")
    }, submit = {
        val initial = amount.toBigDecimalOrNull()
        if (initial != null && initial >= BigDecimal.ZERO && initial.scale() <= 2 &&
            (type != "fixed_deposit" || maturity.matches(Regex("\\d{4}-\\d{2}-\\d{2}")))
        ) onSubmit(type, productId, initial, maturity.ifBlank { null })
    })
}

@Composable
private fun StaffLoanDialog(
    members: List<Member>,
    products: List<Product>,
    onDismiss: () -> Unit,
    onSubmit: (String, String, BigDecimal, Int, String) -> Unit,
) {
    var query by remember { mutableStateOf("") }
    var memberId by remember { mutableStateOf<String?>(null) }
    var productId by remember { mutableStateOf(products.firstOrNull()?.id) }
    var amount by remember { mutableStateOf("") }
    var term by remember { mutableStateOf("") }
    var purpose by remember { mutableStateOf("") }
    val matches = members.filter { it.kycStatus == "approved" && "${it.firstName} ${it.lastName} ${it.memberNo}".contains(query, true) }.take(5)
    FormDialog("Create loan application", onDismiss, content = {
        HelaField(query, { query = it; memberId = null }, "Find approved member")
        matches.forEach { member ->
            HelaTextAction(onClick = { memberId = member.id; query = "${member.firstName} ${member.lastName} · ${member.memberNo}" }, modifier = Modifier.fillMaxWidth()) {
                Text("${member.firstName} ${member.lastName} · ${member.memberNo}", modifier = Modifier.fillMaxWidth())
            }
        }
        products.forEach { product ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                RadioButton(productId == product.id, { productId = product.id })
                Text("${product.productName} · ${product.interestRate}%")
            }
        }
        HelaField(amount, { amount = it }, "Amount (KES)", KeyboardType.Decimal)
        HelaField(term, { term = it }, "Term (months)", KeyboardType.Number)
        HelaField(purpose, { purpose = it }, "Purpose")
    }, submit = {
        val value = amount.toBigDecimalOrNull()
        val months = term.toIntOrNull()
        if (memberId != null && productId != null && value != null && value > BigDecimal.ZERO && value.scale() <= 2 &&
            months != null && months > 0 && purpose.trim().length >= 5
        ) onSubmit(memberId!!, productId!!, value, months, purpose.trim())
    })
}

@Composable
private fun MoneyEntryDialog(
    title: String,
    onDismiss: () -> Unit,
    initialHint: String = "",
    onSubmit: (BigDecimal, String) -> Unit,
) {
    var amount by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    FormDialog(title, onDismiss, content = {
        if (initialHint.isNotBlank()) Text(initialHint, color = Muted)
        HelaField(amount, { amount = it }, "Amount (KES)", KeyboardType.Decimal)
        HelaField(description, { description = it }, "Description")
    }, submit = {
        amount.toBigDecimalOrNull()?.takeIf { it > BigDecimal.ZERO && it.scale() <= 2 }?.let { onSubmit(it, description) }
    })
}

@Composable
private fun TransferEntryDialog(
    viewModel: AppViewModel,
    onDismiss: () -> Unit,
    onSubmit: (String, BigDecimal, String) -> Unit,
) {
    val members by viewModel.members.collectAsStateWithLifecycle()
    val accounts by viewModel.accounts.collectAsStateWithLifecycle()
    var query by remember { mutableStateOf("") }
    var recipientId by remember { mutableStateOf<String?>(null) }
    var destinationId by remember { mutableStateOf<String?>(null) }
    var amount by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    FormDialog("Transfer funds", onDismiss, content = {
        Text("Choose the receiving member and account. Branch and balance checks are performed by the SACCO.", color = Muted, style = MaterialTheme.typography.bodySmall)
        HelaField(query, { query = it; recipientId = null; destinationId = null }, "Find receiving member")
        HelaTextAction(onClick = { viewModel.searchMembers(query) }) { Text("Search members") }
        if (recipientId == null) {
            members.filter { "${it.firstName} ${it.lastName} ${it.memberNo}".contains(query, true) }.take(4).forEach { member ->
                HelaTextAction(onClick = { recipientId = member.id; destinationId = null; viewModel.loadAccounts(member.id) }, modifier = Modifier.fillMaxWidth()) {
                    Text("${member.firstName} ${member.lastName} · ${member.memberNo}", modifier = Modifier.fillMaxWidth())
                }
            }
        } else {
            Text("Select destination account", fontWeight = FontWeight.SemiBold)
            accounts.filter { it.status == "active" && it.accountType == "savings" }.forEach { account ->
                Row(verticalAlignment = Alignment.CenterVertically) {
                    RadioButton(destinationId == account.id, { destinationId = account.id })
                    Text("${account.accountNo} · ${account.accountType}")
                }
            }
        }
        HelaField(amount, { amount = it }, "Amount (KES)", KeyboardType.Decimal)
        HelaField(description, { description = it }, "Description (optional)")
    }, submit = {
        val value = amount.toBigDecimalOrNull()
        if (destinationId != null && value != null && value > BigDecimal.ZERO && value.scale() <= 2) onSubmit(destinationId!!, value, description)
    })
}

@Composable
private fun AccountPickerDialog(title: String, accounts: List<Account>, onDismiss: () -> Unit, onSubmit: (String) -> Unit) {
    var selected by remember(accounts) { mutableStateOf(accounts.firstOrNull { it.status == "active" }?.id) }
    FormDialog(title, onDismiss, content = {
        if (accounts.isEmpty()) Text("No eligible member accounts have loaded.", color = Muted)
        accounts.filter { it.status == "active" && it.accountType == "savings" }.forEach { account ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                RadioButton(selected == account.id, { selected = account.id })
                Text("${account.accountNo} · ${account.accountType} · ${moneyMinor(account.availableBalanceMinor)} available")
            }
        }
    }, submit = { selected?.let(onSubmit) })
}

@Composable
private fun RepaymentEntryDialog(
    loan: LoanRecord,
    accounts: List<Account>,
    onDismiss: () -> Unit,
    onSubmit: (String, BigDecimal) -> Unit,
) {
    var selected by remember(accounts) { mutableStateOf(accounts.firstOrNull { it.status == "active" }?.id) }
    var amount by remember { mutableStateOf("") }
    FormDialog("Repay ${loan.loanNo}", onDismiss, content = {
        Text("Outstanding ${moneyMinor(loan.outstandingPrincipalMinor + loan.outstandingInterestMinor)}", color = Muted)
        accounts.filter { it.status == "active" }.forEach { account ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                RadioButton(selected == account.id, { selected = account.id })
                Text("${account.accountNo} · available ${moneyMinor(account.availableBalanceMinor)}")
            }
        }
        HelaField(amount, { amount = it }, "Payment amount (KES)", KeyboardType.Decimal)
    }, submit = {
        val value = amount.toBigDecimalOrNull()
        if (selected != null && value != null && value > BigDecimal.ZERO && value.scale() <= 2) onSubmit(selected!!, value)
    })
}

@Composable
private fun ProductCreateDialog(onDismiss: () -> Unit, onSubmit: (CreateProductRequest) -> Unit) {
    var code by remember { mutableStateOf("") }
    var name by remember { mutableStateOf("") }
    var type by remember { mutableStateOf("savings") }
    var rate by remember { mutableStateOf("0") }
    var minimum by remember { mutableStateOf("0") }
    var maximum by remember { mutableStateOf("1000000") }
    var months by remember { mutableStateOf("36") }
    FormDialog("New financial product", onDismiss, content = {
        HelaField(code, { code = it }, "Product code")
        HelaField(name, { name = it }, "Product name")
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            listOf("savings", "shares", "fixed_deposit", "loan").forEach { item ->
                FilterChip(type == item, { type = item }, label = { Text(item.replace('_', ' ')) })
            }
        }
        HelaField(rate, { rate = it }, "Interest rate (%)", KeyboardType.Decimal)
        HelaField(minimum, { minimum = it }, if (type == "loan") "Minimum loan (KES)" else "Minimum opening balance (KES)", KeyboardType.Decimal)
        if (type == "loan") {
            HelaField(maximum, { maximum = it }, "Maximum loan (KES)", KeyboardType.Decimal)
            HelaField(months, { months = it }, "Maximum term (months)", KeyboardType.Number)
        }
    }, submit = {
        val rateValue = rate.toDoubleOrNull()
        val minValue = minimum.toBigDecimalOrNull()
        val maxValue = maximum.toBigDecimalOrNull()
        val term = months.toIntOrNull()
        if (code.length >= 2 && code.matches(Regex("[A-Za-z0-9_-]+")) && name.length >= 2 &&
            rateValue != null && rateValue >= 0 && rateValue <= 100 && minValue != null && minValue >= BigDecimal.ZERO &&
            (type != "loan" || maxValue != null && maxValue >= minValue && term != null && term > 0)
        ) {
            val minMinor = minorUnits(minValue)
            onSubmit(CreateProductRequest(
                productCode = code.trim().uppercase(),
                productName = name.trim(),
                productType = type,
                description = null,
                interestRate = rateValue,
                minOpeningBalanceMinor = if (type == "loan") 0 else minMinor,
                minLoanAmountMinor = if (type == "loan") minMinor else 10000,
                maxLoanAmountMinor = if (type == "loan") minorUnits(maxValue!!) else 100000000,
                maxTermMonths = if (type == "loan") term!! else 36,
            ))
        }
    })
}

@Composable
private fun BranchCreateDialog(onDismiss: () -> Unit, onSubmit: (CreateBranchRequest) -> Unit) {
    var code by remember { mutableStateOf("") }
    var name by remember { mutableStateOf("") }
    var county by remember { mutableStateOf("") }
    var location by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var head by remember { mutableStateOf(false) }
    FormDialog("Create branch", onDismiss, content = {
        HelaField(code, { code = it }, "Branch code")
        HelaField(name, { name = it }, "Branch name")
        HelaField(county, { county = it }, "County")
        HelaField(location, { location = it }, "Location")
        HelaField(phone, { phone = it }, "Phone", KeyboardType.Phone)
        HelaField(email, { email = it }, "Email", KeyboardType.Email)
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(head, { head = it })
            Text("Head office")
        }
    }, submit = {
        if (code.length >= 2 && code.matches(Regex("[A-Za-z0-9_-]+")) && name.length >= 2) {
            onSubmit(CreateBranchRequest(code.trim().uppercase(), name.trim(), county.ifBlank { null }, location.ifBlank { null }, phone.ifBlank { null }, email.ifBlank { null }, head))
        }
    })
}

@Composable
private fun TextEntryDialog(
    title: String,
    subtitle: String,
    label: String,
    onDismiss: () -> Unit,
    onSubmit: (String) -> Unit,
) {
    var value by remember { mutableStateOf("") }
    FormDialog(title, onDismiss, content = {
        Text(subtitle, color = Muted)
        HelaField(value, { value = it }, label, singleLine = false)
    }, submit = { if (value.trim().length >= 5) onSubmit(value.trim()) })
}

@Composable
private fun FormDialog(
    title: String,
    onDismiss: () -> Unit,
    content: @Composable ColumnScope.() -> Unit,
    submit: () -> Unit,
) {
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(title, fontWeight = FontWeight.Bold) },
        text = {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 470.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp),
                content = content,
            )
        },
        confirmButton = { HelaTextAction(onClick = submit) { Text("Continue") } },
        dismissButton = { HelaTextAction(onClick = onDismiss) { Text("Cancel") } },
        shape = RoundedCornerShape(24.dp),
    )
}

@Composable
private fun MemberCard(member: Member) {
    GlassPanel(Modifier.fillMaxWidth()) {
        Row(Modifier.padding(13.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("${member.firstName} ${member.lastName}", fontWeight = FontWeight.SemiBold)
                Text("${member.memberNo} · ${member.phone ?: "No phone"}", color = Muted, style = MaterialTheme.typography.labelSmall)
            }
            StatusTag(member.kycStatus)
        }
    }
}

@Composable
private fun AccountRow(account: Account) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(account.accountNo, fontWeight = FontWeight.SemiBold)
            Text("${account.accountType.replace('_', ' ')} · ${account.status}", color = Muted, style = MaterialTheme.typography.labelSmall)
        }
        Text(moneyMinor(account.balanceMinor), color = Leaf, fontWeight = FontWeight.Bold)
    }
}

@Composable
private fun SummaryTile(title: String, value: String, modifier: Modifier, note: String) {
    val icon = when (title) {
        "Members" -> Icons.Outlined.Groups
        "KYC queue" -> Icons.Outlined.FactCheck
        "Loans" -> Icons.Outlined.AccountBalance
        else -> Icons.Outlined.Assignment
    }
    val colors = when (title) { "Members" -> Sky; "KYC queue" -> Sun; "Loans" -> Lime; else -> Grape }
    GlassPanel(modifier) {
        Column(Modifier.fillMaxWidth().background(Brush.linearGradient(colors.map { it.copy(alpha = .28f) })).padding(14.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                GlossIcon(icon, colors, 34)
                Text(title, color = Muted, style = MaterialTheme.typography.labelMedium, maxLines = 1)
            }
            Text(value, fontSize = 29.sp, fontWeight = FontWeight.Bold, color = Color.White)
            Text(note, color = Muted, style = MaterialTheme.typography.labelSmall)
        }
    }
}

@Composable
private fun ProfileLine(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
        Text(label, color = Muted, style = MaterialTheme.typography.bodySmall)
        Text(value, fontWeight = FontWeight.Medium, style = MaterialTheme.typography.bodySmall)
    }
}

private fun moneyMinor(amount: Long): String = formatMoney(amount / 100.0)
private fun minorUnits(amount: BigDecimal): Long = amount.setScale(2).movePointRight(2).longValueExact()
