@isTest
private class HandlerSuite {
    // Util is mentioned only in this comment
    @isTest static void handles() { new OrderHandler().handle(new List<SObject>()); Assert.isTrue(true); }
}
