#---------------------------------------------IMPORTS-------------------------------------------------------#
#gui stuff
import tkinter as tk #Imports tkinter to be used in the program
from tkinter import messagebox #Imports messagebox from tkinter to be used in the program
from tkinter import ttk #Imports ttk from tkinter to be used in the program

#hash stuff
import hashlib #Imports hashlib to be used in the program
from hashlib import sha256 #Imports sha256 from hashlib to be used in the program

#database stuff
import sqlite3 #Imports sqlite3 to be used in the program
import datetime #Imports datetime to be used in the program

#qr code stuff
import qrcode
from PIL import Image, ImageTk
import secrets
import string

#i could not get the api to work

#---------------------------------------------DATABASE FUNCTIONS---------------------------------------------#
#connect to database to be used to save the users data
def connectToDatabase():
    conn = sqlite3.connect('cryptoInventory.db') #connects to the database file
    return conn #returns the connection object to be used later

#create the database for the users if the file does not exist
def createTables():
    conn = connectToDatabase() #connects to the database
    cursor = conn.cursor() #creates a cursor object to execute SQL commands

    #users table being created
    cursor.execute(""" 
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            passwordHash TEXT NOT NULL,
            age INTEGER NOT NULL,
            createdAt TEXT NOT NULL,
            walletAddress TEXT
        )
    """)   #creates the users table if it does not already exist

    #assets table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            userId INTEGER NOT NULL,
            assetName TEXT NOT NULL,
            amount REAL NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (userId) REFERENCES users(id)
        )
    """)


    #transactions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            userId INTEGER NOT NULL,
            type TEXT NOT NULL,
            assetName TEXT NOT NULL,
            amount REAL NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (userId) REFERENCES users(id)
        )
    """)

    #now all data can be stored permenently

    conn.commit() #commits the changes to the database
    conn.close() #closes the connection to the database

#retrieve user assets from the database
def loadUserAssets(userId):
    conn = connectToDatabase()
    cursor = conn.cursor()
    cursor.execute("SELECT assetName, price, amount FROM assets WHERE userId = ?", (userId,)) #retrieves the assets for the given user id
    rows = cursor.fetchall()
    conn.close()

    assetData = [] #the list is created with no values to hold the asset data
    totalValue = 0 

    for assetName, price, amount in rows: #iterates through each asset retrieved from the database
        value = round(price * amount, 2) 
        assetData.append((assetName, f"${price:.2f}", amount, f"${value:.2f}"))
        totalValue += value #works out the total value to show later

    return assetData, round(totalValue, 2)

#save transaction to the database
def logTransaction(userId, txType, assetName, amount, cursor):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") #date and time

    #it will use the curser from the other functions to prevent 2 connections at once
    cursor.execute("""
        INSERT INTO transactions (userId, type, assetName, amount, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (userId, txType, assetName, amount, timestamp))



#---------------------------------------------SETTINGS FUNCTIONS-------------------------------------------------------#
#open settings
def openSettingsWindow(userId): #actual settings window
        settingsWindow = tk.Toplevel() #the new window
        settingsWindow.title("Account Settings")
        settingsWindow.geometry("400x400")

        #get current user info
        conn = connectToDatabase()
        cursor = conn.cursor()
        cursor.execute("SELECT username, age FROM users WHERE id = ?", (userId,))
        username, age = cursor.fetchone() #saves the information
        conn.close()

        tk.Label(settingsWindow, text="Update Username:").pack() #to change their username
        usernameEntry = tk.Entry(settingsWindow)
        usernameEntry.insert(0, username)
        usernameEntry.pack()

        tk.Label(settingsWindow, text="Update Password:").pack() #to change their password
        passwordEntry = tk.Entry(settingsWindow, show="*")
        passwordEntry.pack()
        
        tk.Label(settingsWindow, text="Confirm New Password:").pack()
        confirmPasswordEntry = tk.Entry(settingsWindow, show="*")
        confirmPasswordEntry.pack()

        tk.Label(settingsWindow, text="Update Age:").pack() #to change their age
        ageEntry = tk.Entry(settingsWindow)
        ageEntry.insert(0, age)
        ageEntry.pack()
        def updateDetails():
            newUsername = usernameEntry.get().strip()
            newPassword = passwordEntry.get().strip()
            confirmPassword = confirmPasswordEntry.get().strip()
            newAgeText = ageEntry.get().strip()

            if not newUsername: #validation to make sure they put a username
                messagebox.showerror("Error", "Username cannot be empty")
                return

            try:
                newAge = int(newAgeText)
            except ValueError:
                messagebox.showerror("Error", "Age must be a number") #validation
                return

            if newAge < 18: #to prevent them changing to under 18
                messagebox.showerror("Error", "You must be at least 18")
                return

            conn = connectToDatabase()
            cursor = conn.cursor()

            #update username
            try:
                cursor.execute("UPDATE users SET username = ? WHERE id = ?", (newUsername, userId))
            except sqlite3.IntegrityError: #if the username is already taken
                messagebox.showerror("Error", "Username already taken")
                conn.close()
                return

            #update password only if entered
            if newPassword.strip():
                hashed = hashPassword(newPassword)
                cursor.execute("UPDATE users SET passwordHash = ? WHERE id = ?", (hashed, userId))
            
            if newPassword.strip():  #check if they want to change their password
                if newPassword != confirmPassword:
                    messagebox.showerror("Error", "Passwords do not match")
                    conn.close()
                    return
                
            #update age
            cursor.execute("UPDATE users SET age = ? WHERE id = ?", (newAge, userId))

            conn.commit()
            conn.close()

            messagebox.showinfo("Success", "Details updated. Please log in again.") #tells user to log back in
            settingsWindow.destroy()
            returnToMainMenu()

        def deleteAccount(): #so they can delete their account
            confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete your account? This cannot be undone.") #to make sure they want to delete
            if not confirm:
                return #if they say no then return

            conn = connectToDatabase()
            cursor = conn.cursor()

            #delete user assets and transactions and username
            cursor.execute("DELETE FROM assets WHERE userId = ?", (userId,))
            cursor.execute("DELETE FROM transactions WHERE userId = ?", (userId,))
            cursor.execute("DELETE FROM users WHERE id = ?", (userId,))

            conn.commit()
            conn.close()

            messagebox.showinfo("Deleted", "Your account has been deleted.")
            settingsWindow.destroy()
            returnToMainMenu() #send them back to main menu
        #buttons on the settings window
        tk.Button(settingsWindow, text="Save Changes", command=updateDetails).pack(pady=10)
        tk.Button(settingsWindow, text="Delete Account", fg="red", command=deleteAccount).pack(pady=10)
        tk.Button(settingsWindow, text="Close", command=settingsWindow.destroy).pack(pady=10)



#---------------------------------------------DASHBOARD FUNCTIONS-------------------------------------------------------#
#main dashboard
def openDashboardWindow(userId, walletAddress):
    #opens the dashboard window after successful login
    #it actually creates new buttons on the same window to simulate a new window
    for widget in mainWindow.winfo_children():
        widget.destroy()

    mainWindow.title("Crypto Inventory Dashboard")

    #retrieve username from database
    conn = connectToDatabase()
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users WHERE id = ?", (userId,))
    username = cursor.fetchone()[0]
    conn.close()

    #welcome then their username
    tk.Label(mainWindow, text=f"Welcome {username}", font=("Arial", 24)).pack(pady=20)

    #settings button
    settingsButton = tk.Button(mainWindow, text="Settings", font=("Arial", 12), command=lambda: openSettingsWindow(userId))
    settingsButton.place(x=700, y=10)  #to place it in the top right corner (keep it out of the way)

    #search bar to search through owned assets
    searchFrame = tk.Frame(mainWindow)
    searchFrame.pack(pady=5)
    tk.Label(searchFrame, text="Search Assets:").pack(side="left", padx=5) #the search bar
    searchEntry = tk.Entry(searchFrame)
    searchEntry.pack(side="left", padx=5)

    def filterAssets(): #the search function
        term = searchEntry.get().strip().lower()
        #clear the table
        assetTable.delete(*assetTable.get_children()) #remove everything from the table

        #add the assets that are searched
        assets, _ = loadUserAssets(userId)
        for row in assets:
            assetName = row[0].lower() #make sure its lowercase like how the assets are saved
            if term in assetName:
                assetTable.insert("", tk.END, values=row) #add the assets back

    tk.Button(searchFrame, text="Search", command=filterAssets).pack(side="left", padx=5)
    tk.Button(searchFrame, text="Reset", command=lambda: refreshAssets()).pack(side="left", padx=5) #to remove the effect of the search

    def refreshAssets(): #the reset function
        assetTable.delete(*assetTable.get_children()) #remove all searched items
        assets, totalValue = loadUserAssets(userId)
        for row in assets:
            assetTable.insert("", tk.END, values=row) #add all assets back
        totalValueLabel.config(text=f"Total Portfolio Value: ${totalValue:.2f}")

    #asset table that contains the users assets
    assetTable = ttk.Treeview(mainWindow, columns=("Crypto", "Price", "Balance", "Value"), show="headings", height=10) #table creation
    #define headings and column widths
    assetTable.heading("Crypto", text="Crypto")
    assetTable.heading("Price", text="Market Price (USD)")
    assetTable.heading("Balance", text="Balance")
    assetTable.heading("Value", text="Value (USD)")
    assetTable.column("Crypto", width=130)
    assetTable.column("Price", width=120)
    assetTable.column("Balance", width=100)
    assetTable.column("Value", width=100)
    assetTable.pack(pady=10)

    #load assets into the table
    assets, totalValue = loadUserAssets(userId)
    for row in assets:
        assetTable.insert("", tk.END, values=row)
    #total value
    totalValueLabel = tk.Label(mainWindow, text=f"Total Portfolio Value: ${totalValue:.2f}", font=("Arial", 16))
    totalValueLabel.pack(pady=10)
    
    #button frame
    buttonFrame = tk.Frame(mainWindow)
    buttonFrame.pack(pady=20)

    #add Asset button
    addButton = tk.Button(buttonFrame, text="Add Asset", font=("Arial", 14), width=15, command=lambda: AddAssetWindow(userId, assetTable, totalValueLabel)).pack(side="left", padx=10)

    #Cash Out button
    tk.Button(buttonFrame,text="Cash Out",font=("Arial", 14),width=15,command=lambda: CashOutWindow(userId, assetTable, totalValueLabel)).pack(side="left", padx=10)

    #Receive Crypto button
    tk.Button(buttonFrame,text="Receive Crypto",font=("Arial", 14),width=15,command=lambda: ReceiveCryptoWindow(userId, walletAddress, assetTable, totalValueLabel)).pack(side="left", padx=10)

    #View Transactions button
    tk.Button(buttonFrame,text="View Transactions",font=("Arial", 14),width=18, command=lambda: ViewTransactionsWindow(userId)).pack(side="left", padx=10)

    #logout button that will simulate going back to the main menu
    tk.Button(mainWindow, text="Logout", font=("Arial", 14), width=10, command=returnToMainMenu).pack(pady=20)


#ADD ASSET BUTTON
def AddAssetWindow(userId, assetTable, totalValueLabel): #creates new window to add an asset
    addWindow = tk.Toplevel()
    addWindow.title("Add Asset")
    addWindow.geometry("400x300")

    #asset name
    tk.Label(addWindow, text="Asset Name:").pack()
    assetNameEntry = tk.Entry(addWindow)
    assetNameEntry.pack()

    #amount of crypto they want to add
    tk.Label(addWindow, text="Amount:").pack()
    amountEntry = tk.Entry(addWindow)
    amountEntry.pack()

    #market price of the crypto
    tk.Label(addWindow, text="Market Price (USD):").pack()
    priceEntry = tk.Entry(addWindow)
    priceEntry.pack()

    def saveAsset(): #saves the asset to the table
        assetName = assetNameEntry.get().strip().lower() #makes it all lowercase
        amountText = amountEntry.get().strip()
        priceText = priceEntry.get().strip()

        if not assetName or not amountText or not priceText: #validation to make sure they entered into all fields
            messagebox.showerror("Error", "All fields must be filled")
            return

        try:
            amount = float(amountText) #convert to float
            price = float(priceText) #convert to float
        except ValueError:
            messagebox.showerror("Error", "Amount and price must be numbers") #validation (are they numbers)
            return

        conn = connectToDatabase()
        cursor = conn.cursor()

        #check if asset already exists
        #before if you added an asset that already exists it would add a copy and then crash when trying to cash out either of them
        cursor.execute("""
            SELECT amount FROM assets
            WHERE userId = ? AND assetName = ?
        """, (userId, assetName))
        result = cursor.fetchone()

        if result:  #if asset exists it will update it
            newAmount = result[0] + amount #adds to existing amount
            cursor.execute("""
                UPDATE assets
                SET amount = ?, price = ?
                WHERE userId = ? AND assetName = ?
            """, (newAmount, price, userId, assetName))
        else:  #if asset doesn't exist make a new one
            if amount > 0 and price > 0: #validation to make sure they are positive numbers
                cursor.execute("""
                    INSERT INTO assets (userId, assetName, price, amount)
                    VALUES (?, ?, ?, ?)
                """, (userId, assetName, price, amount))
            else: #if they are not positive numbers
                messagebox.showerror("Error", "Amount and price must be greater than zero.")
                return

        logTransaction(userId, "add", assetName, amount, cursor) #log the transaction
        conn.commit()
        conn.close()

        #inform user it worked
        messagebox.showinfo("Success", f"{assetName} added at ${price:.2f}")
        addWindow.destroy()

        #update dashboard the user sees
        assetTable.delete(*assetTable.get_children())
        assets, totalValue = loadUserAssets(userId)
        for row in assets:
            assetTable.insert("", tk.END, values=row)
        totalValueLabel.config(text=f"Total Portfolio Value: ${totalValue:.2f}")

    tk.Button(addWindow, text="Save", command=saveAsset).pack(pady=10)
    tk.Button(addWindow, text="Close", command=addWindow.destroy).pack()

#CASH OUT BUTTON
def CashOutWindow(userId, assetTable, totalValueLabel):
    cashWindow = tk.Toplevel()
    cashWindow.title("Cash Out")
    cashWindow.geometry("400x300")

    #get all the assets the user has
    conn = connectToDatabase()
    cursor = conn.cursor()
    cursor.execute("SELECT assetName, amount FROM assets WHERE userId = ?", (userId,))
    userAssets = cursor.fetchall()
    conn.close()

    if not userAssets: #if the user has no assets
        messagebox.showerror("Error", "You do not own any assets to cash out.")
        cashWindow.destroy()
        conn.close() #close connection
        return

    #dropdown to select the asset (create a list of asset names)
    assetNames = [row[0] for row in userAssets]

    tk.Label(cashWindow, text="Select Asset:").pack()
    selectedAsset = tk.StringVar(cashWindow)
    selectedAsset.set(assetNames[0])  #top asset they own

    dropdown = ttk.Combobox(cashWindow, textvariable=selectedAsset, values=assetNames, state="readonly") #so they cannot type their own value
    dropdown.pack()

    tk.Label(cashWindow, text="Amount to Cash Out:").pack() #amount they want to cash out
    amountEntry = tk.Entry(cashWindow)
    amountEntry.pack()

    #cashing out
    def cashOut(amountToCash):
        assetName = selectedAsset.get().lower() #get the selected asset name

        #validation
        if amountToCash <= 0:
            messagebox.showerror("Error", "Amount must be greater than zero.") #so they cannot put a negative value or 0
            return

        conn = connectToDatabase()
        cursor = conn.cursor()

        #get the amount of asset they own
        cursor.execute("""
            SELECT amount FROM assets
            WHERE userId = ? AND assetName = ?
        """, (userId, assetName))
        result = cursor.fetchone()

        currentAmount = result[0] #the amount they currently own

        if amountToCash > currentAmount: #if they try to cash out more than they own
            messagebox.showerror("Error", "You cannot cash out more than you own.")
            conn.close()
            return

        newAmount = currentAmount - amountToCash #the new amount they will have after cashing out

        #the change to the asset after the cash out
        if newAmount == 0: #if they are cashing out all of it
            cursor.execute("""
                DELETE FROM assets
                WHERE userId = ? AND assetName = ?
            """, (userId, assetName))
        else: #if they are cashing out part of it
            cursor.execute("""
                UPDATE assets
                SET amount = ?
                WHERE userId = ? AND assetName = ?
            """, (newAmount, userId, assetName))

        #log the cash out transaction
        logTransaction(userId, "cashOut", assetName, amountToCash, cursor)
        
        #save to the database
        conn.commit()
        conn.close()

        #let the user know it worked
        messagebox.showinfo("Success", f"Cashed out {amountToCash} {assetName}.")
        cashWindow.destroy()

        #update the dashboard
        assetTable.delete(*assetTable.get_children())
        assets, totalValue = loadUserAssets(userId)
        for row in assets:
            assetTable.insert("", tk.END, values=row)
        totalValueLabel.config(text=f"Total Portfolio Value: ${totalValue:.2f}")

    #the buttons on the cash out window
    def cashOutButton():
        amountText = amountEntry.get().strip()
        if not amountText:
            messagebox.showerror("Error", "Please enter an amount.") #validation (if the field is empty)
            return
        try:
            amount = float(amountText)
        except ValueError:
            messagebox.showerror("Error", "Amount must be a number.") #validation (if they put letters in)
            return
        cashOut(amount)

    def cashOutAllButton():
        assetName = selectedAsset.get().lower() #the asset they want to sell all of

        #getting how much they have
        conn = connectToDatabase()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT amount FROM assets
            WHERE userId = ? AND assetName = ?
        """, (userId, assetName))
        fullAmount = cursor.fetchone()[0]
        conn.close()

        cashOut(fullAmount) #use cash out to get rid of all of it

    #the actual buttons settings
    tk.Button(cashWindow, text="Cash Out All", command=cashOutAllButton).pack(pady=10)
    tk.Button(cashWindow, text="Cash Out Amount", command=cashOutButton).pack(pady=10)
    tk.Button(cashWindow, text="Close", command=cashWindow.destroy).pack()

#view transactions for the user
def ViewTransactionsWindow(userId):
    #the table window creation
    txWindow = tk.Toplevel()
    txWindow.title("Transaction History")
    txWindow.geometry("600x400")

    #creating the table
    txTable = ttk.Treeview(txWindow,columns=("Type", "Asset", "Amount", "Timestamp"),show="headings",height=15)
    txTable.heading("Type", text="Type")
    txTable.heading("Asset", text="Asset")
    txTable.heading("Amount", text="Amount")
    txTable.heading("Timestamp", text="Timestamp")
    txTable.column("Type", width=100)
    txTable.column("Asset", width=120)
    txTable.column("Amount", width=100)
    txTable.column("Timestamp", width=200)
    txTable.pack(pady=10, fill="both", expand=True)

    #get transactions
    conn = connectToDatabase()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT type, assetName, amount, timestamp
        FROM transactions
        WHERE userId = ?
        ORDER BY timestamp DESC
    """, (userId,))
    rows = cursor.fetchall()
    conn.close()

    #add them to the table the user sees
    for row in rows:
        txTable.insert("", tk.END, values=row)

    tk.Button(txWindow, text="Close", command=txWindow.destroy).pack(pady=10)

#the random address for the qr
def generateRandomWalletAddress(length=32): #the length of the address
    chars = string.ascii_letters + string.digits #letters and numbers
    return ''.join(secrets.choice(chars) for _ in range(length))

#recieve crypto button functions
def ReceiveCryptoWindow(userId, walletAddress, assetTable, totalValueLabel):
    receiveWindow = tk.Toplevel()
    receiveWindow.title("Receive Crypto")
    receiveWindow.geometry("800x700")

    tk.Label(receiveWindow, text="Your Wallet Address:").pack() #wallet address label
    walletEntry = tk.Entry(receiveWindow, width=40)
    walletEntry.insert(0, walletAddress)
    walletEntry.config(state="readonly")
    walletEntry.pack()

    qrLabel = tk.Label(receiveWindow) 
    qrLabel.pack(pady=10)

    def showQRCode(): #generate and show the qr code
        wallet = walletEntry.get().strip() 
        if not wallet: #validation
            messagebox.showerror("Error", "Wallet address cannot be empty.")
            return

        #generate qr code
        qr = qrcode.QRCode(version=1, box_size=10, border=2)
        qr.add_data(wallet)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        qrImage = ImageTk.PhotoImage(img)

        qrLabel.config(image=qrImage)
        qrLabel.image = qrImage #the reference

    tk.Button(receiveWindow, text="Generate QR Code", command=showQRCode).pack(pady=5)


    #users assets (to add more to existing ones)
    conn = connectToDatabase()
    cursor = conn.cursor()
    cursor.execute("SELECT assetName FROM assets WHERE userId = ?", (userId,))
    ownedAssets = [row[0] for row in cursor.fetchall()]
    conn.close()
    tk.Label(receiveWindow, text="Select Existing Asset (optional):").pack()
    selectedAsset = tk.StringVar(receiveWindow)
    selectedAsset.set("None")
    dropdownValues = ["None"] + ownedAssets

    dropdown = ttk.Combobox(
        receiveWindow,
        textvariable=selectedAsset,
        values=dropdownValues,
        state="readonly" #prevents typing their own value
    )
    dropdown.pack()

    #a new asset to receive
    tk.Label(receiveWindow, text="Or Enter New Asset Name:").pack()
    newAssetEntry = tk.Entry(receiveWindow)
    newAssetEntry.pack()

    #amount
    tk.Label(receiveWindow, text="Amount to Receive:").pack()
    amountEntry = tk.Entry(receiveWindow)
    amountEntry.pack()

    #market price
    tk.Label(receiveWindow, text="Market Price (USD):").pack()
    priceEntry = tk.Entry(receiveWindow)
    priceEntry.pack()

    #function to receive
    def receive():
        chosen = selectedAsset.get()
        newAsset = newAssetEntry.get().strip().lower()
        amountText = amountEntry.get().strip()
        priceText = priceEntry.get().strip()

        #validation
        if chosen == "None" and not newAsset:
            messagebox.showerror("Error", "Select an asset or enter a new one.")
            return

        if chosen != "None" and newAsset:
            messagebox.showerror("Error", "Choose ONLY one: dropdown OR new asset name.")
            return

        assetName = newAsset if newAsset else chosen.lower()

        if not amountText or not priceText:
            messagebox.showerror("Error", "Amount and price must be filled.")
            return

        try:
            amount = float(amountText)
            price = float(priceText)
        except ValueError:
            messagebox.showerror("Error", "Amount and price must be numbers.")
            return

        if amount <= 0 or price <= 0:
            messagebox.showerror("Error", "Amount and price must be greater than zero.")
            return

        #update database
        conn = connectToDatabase()
        cursor = conn.cursor()

        #check if asset already exists
        cursor.execute("""
            SELECT amount FROM assets
            WHERE userId = ? AND assetName = ?
        """, (userId, assetName))
        result = cursor.fetchone()

        if result: #if it exists
            newAmount = result[0] + amount
            cursor.execute("""
                UPDATE assets
                SET amount = ?, price = ?
                WHERE userId = ? AND assetName = ?
            """, (newAmount, price, userId, assetName))
        else: #if it does not exist
            cursor.execute("""
                INSERT INTO assets (userId, assetName, price, amount)
                VALUES (?, ?, ?, ?)
            """, (userId, assetName, price, amount))

        #log transaction
        logTransaction(userId, "receive", assetName, amount, cursor)

        conn.commit()
        conn.close()

        messagebox.showinfo("Success", f"Received {amount} {assetName}.")
        showQRCode()
        receiveWindow.destroy()

        #refresh dashboard
        assetTable.delete(*assetTable.get_children())
        assets, totalValue = loadUserAssets(userId)
        for row in assets:
            assetTable.insert("", tk.END, values=row)
        totalValueLabel.config(text=f"Total Portfolio Value: ${totalValue:.2f}")

    tk.Button(receiveWindow, text="Receive", command=receive).pack(pady=10)
    tk.Button(receiveWindow, text="Close", command=receiveWindow.destroy).pack()


def returnToMainMenu(): #go back to the main menu
    #Clear the window
    for widget in mainWindow.winfo_children():
        widget.destroy() #removes all widgets from the dashboard to make it seem like you went back

    mainWindow.title("Crypto Inventory") #replaces the title of the main window

    #return to the original main menu
    titleText = tk.Label(mainWindow, text="Crypto Inventory Main Menu:", font=("Arial",24))
    titleText.pack()

    loginButton = tk.Button(mainWindow, text="Log In", font=("Arial",16), activebackground="grey", command=openLoginWindow, width=15)
    loginButton.pack()

    signupButton = tk.Button(mainWindow, text="Sign Up", font=("Arial",16), activebackground="grey", command=openSignupWindow, width=15)
    signupButton.pack()

    quitButton = tk.Button(mainWindow, text="Quit", font=("Arial",16), activebackground="grey", command=mainWindow.quit, width=8)
    quitButton.pack()


#---------------------------------------------SIGN UP FUNCTIONS-------------------------------------------------------#
#hash the password using sha256 function
def hashPassword(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

#add the new user to the database
def addUser(username, passwordHash, age): #adds a new user to the database
    print("added user called with:", username, passwordHash, age) #debugging statement

    if age < 18: #checks if the user is at least 18 years old
        print("Age too low")
        return "You must be at least 18 years old to register"

    try:
        conn = connectToDatabase() #connects to the database
        cursor = conn.cursor()
        walletAddress = generateRandomWalletAddress() #generates a random wallet address for the new user
        createdAt = datetime.datetime.now().isoformat() #gets the current date and time
        cursor.execute("""
            INSERT INTO users (username, passwordHash, age, createdAt, walletAddress)
            VALUES (?, ?, ?, ?, ?)
        """, (username, passwordHash, age, createdAt, walletAddress))
        conn.commit() #saves the changes to the database
        conn.close()
        print("User added successfully")
        return "Success"

    except sqlite3.IntegrityError: #if the username already exists in the database
        print("Username already exists")
        conn.close()
        return "Username already exists"
    
#signup window open
def openSignupWindow():
    #window settings
    signupWindow = tk.Toplevel()
    signupWindow.title("Sign Up")
    signupWindow.geometry("400x400")

    tk.Label(signupWindow, text="Username:").pack() #username label
    usernameEntry = tk.Entry(signupWindow)
    usernameEntry.pack()

    tk.Label(signupWindow, text="Password:").pack() #password label
    passwordEntry = tk.Entry(signupWindow, show="*")
    passwordEntry.pack()

    tk.Label(signupWindow, text="Confirm Password:").pack() #confirm password label
    confirmPasswordEntry = tk.Entry(signupWindow, show="*")
    confirmPasswordEntry.pack()

    tk.Label(signupWindow, text="Age:").pack() #age label
    ageEntry = tk.Entry(signupWindow)
    ageEntry.pack()

    def registerUser(): #register user function
        #get user input
        username = usernameEntry.get()
        password = passwordEntry.get()
        confirmPassword = confirmPasswordEntry.get()
        ageText = ageEntry.get()

        #print("Raw input =", username, password, ageText) #for debugging (commented out to prevent password showing in console)
        #input validation
        if not username.strip():
            messagebox.showerror("Error", "Username cannot be empty")
            signupWindow.lift()  # bring the signup window to the front
            return 

        if not password.strip(): #checks for empty password
            messagebox.showerror("Error", "Password cannot be empty")
            signupWindow.lift()  # bring the signup window to the front
            return

        if password != confirmPassword: #password match check
            messagebox.showerror("Error", "Passwords do not match")
            signupWindow.lift()  # bring the signup window to the front
            return

        #password strength validation
        if len(password) < 6: #minimum length check
            messagebox.showerror("Error", "Password must be at least 6 characters long")
            signupWindow.lift()  # bring the signup window to the front
            return

        if not any(char.isalpha() for char in password): #letter check
            messagebox.showerror("Error", "Password must contain at least one letter")
            signupWindow.lift()  # bring the signup window to the front
            return

        if not any(char.isdigit() for char in password): #number check
            messagebox.showerror("Error", "Password must contain at least one number")
            signupWindow.lift()  # bring the signup window to the front
            return
        #age validation
        try:
            age = int(ageText)
        except ValueError: #if age is not a number
            messagebox.showerror("Error", "Age must be a number")
            signupWindow.lift()  # bring the signup window to the front
            return

        passwordHash = hashPassword(password) #hash the password
        result = addUser(username, passwordHash, age) #add the user to the database

        print("addUser returned:", result) #debug
        messagebox.showinfo("Registration", result) #show the result of the registration to the user
        signupWindow.destroy() #close the signup window atfer registration

    tk.Button(signupWindow, text="Register", command=registerUser).pack()
    tk.Button(signupWindow, text="Close", command=signupWindow.destroy).pack()


#---------------------------------------------LOGIN FUNCTIONS-------------------------------------------------------#
def verifyUser(username, passwordHash):  # verifies the user login credentials
    conn = connectToDatabase()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, walletAddress FROM users WHERE username = ? AND passwordHash = ?",
        (username, passwordHash)
    )
    result = cursor.fetchone()
    conn.close()

    if result is None:
        return None  # invalid username or password

    userId, walletAddress = result
    return userId, walletAddress


#login window open
def openLoginWindow():
    #window settings
    loginWindow = tk.Toplevel()
    loginWindow.title("Log In")
    loginWindow.geometry("400x300")

    tk.Label(loginWindow, text="Username:").pack() #username label
    usernameEntry = tk.Entry(loginWindow)
    usernameEntry.pack()

    tk.Label(loginWindow, text="Password:").pack() #password label
    passwordEntry = tk.Entry(loginWindow, show="*")
    passwordEntry.pack()
    

    def attemptLogin(): #attempt login function
        #get user input
        username = usernameEntry.get()
        password = passwordEntry.get()

        if not username.strip(): #checks for empty username
            messagebox.showerror("Error", "Username cannot be empty") 
            loginWindow.lift()  # bring the login window to the front
            return

        if not password.strip(): #checks for empty password
            messagebox.showerror("Error", "Password cannot be empty")
            loginWindow.lift()  # bring the login window to the front
            return

        passwordHash = hashPassword(password)  # hash the password
        result = verifyUser(username, passwordHash)  # verify the user credentials

        if result is None:  # if login failed
            messagebox.showerror("Error", "Invalid username or password")
            loginWindow.lift()  # bring the login window to the front
        else:  # if login successful
            userId, walletAddress = result
            messagebox.showinfo("Success", "Login successful")
            loginWindow.destroy()
            openDashboardWindow(userId, walletAddress)


    tk.Button(loginWindow, text="Submit", command=attemptLogin).pack() #submit button
    tk.Button(loginWindow, text="Close", command=loginWindow.destroy).pack()



#---------------------------------------------MAIN WINDOW-------------------------------------------------------#
#MAIN WINDOW SETTINGS
mainWindow = tk.Tk() #creates the main window with no parameters
mainWindow.geometry("800x600") #sets the size of the main window
mainWindow.title("Crypto Inventory") #sets the title of the main window

#MAIN SCREEN ITEMS
#title text
titleText = tk.Label(mainWindow, text="Crypto Inventory Main Menu:", font=("Arial",24)) #creates a label with specified text and font
titleText.pack() #adds the label to the window

#log in button
loginButton = tk.Button(mainWindow, text="Log In", font=("Arial",16), activebackground="grey", command=openLoginWindow, width=15) #creates a log in button with specified text and font
loginButton.pack() #adds the log in button to the window

#sign up button
signupButton = tk.Button(mainWindow, text="Sign Up", font=("Arial",16), activebackground="grey", command=openSignupWindow, width=15) #creates a sign up button with specified text and font
signupButton.pack() #adds the sign up button to the window

#quit button
quitButton = tk.Button(mainWindow, text="Quit", font=("Arial",16), activebackground="grey", command=mainWindow.quit, width=8) #creates a quit button that quits the program when clicked
quitButton.pack() #adds the quit button to the window

#--------------------------------------------MAIN-------------------------------------------------------#
createTables() #creates the database tables if they do not already exist
mainWindow.mainloop() #runs the main window loop to keep the window open