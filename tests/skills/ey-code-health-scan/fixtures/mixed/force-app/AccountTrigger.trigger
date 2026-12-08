trigger AccountTrigger on Account (before insert) {
    for (Account a : Trigger.new) {
        if (a.Name == null) { a.Name = 'n/a'; }
    }
}
